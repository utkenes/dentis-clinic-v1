import pytest
from datetime import datetime, date, timedelta, timezone
from app.models.clinic import Clinic, SubscriptionStatus
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.service import Service
from app.models.treatment_room import TreatmentRoom
from app.models.appointment import Appointment, AppointmentStatus
from app.services import appointment_operations_service, clinic_service


@pytest.fixture
def setup_occupancy_data(test_db):
    db = test_db

    clinic = Clinic(
        name="Occupancy Test Clinic",
        slug="occ-clinic",
        subscription_status=SubscriptionStatus.ACTIVE.value,
    )
    db.add(clinic)
    db.commit()

    admin = User(
        email="occ_admin@clinic.com",
        password_hash="hashed",
        role=UserRole.ADMIN,
        clinic_id=clinic.id,
        is_active=True,
    )
    doc_user = User(
        email="occ_doc@clinic.com",
        password_hash="hashed",
        role=UserRole.DOCTOR,
        clinic_id=clinic.id,
        is_active=True,
    )
    pat1_user = User(
        email="ali@test.com",
        password_hash="hashed",
        role=UserRole.PATIENT,
        clinic_id=clinic.id,
        is_active=True,
    )
    pat2_user = User(
        email="zeynep@test.com",
        password_hash="hashed",
        role=UserRole.PATIENT,
        clinic_id=clinic.id,
        is_active=True,
    )
    db.add_all([admin, doc_user, pat1_user, pat2_user])
    db.commit()

    doc = Doctor(
        clinic_id=clinic.id,
        user_id=doc_user.id,
        first_name="Ayşe",
        last_name="Doktor",
        specialty="General",
        is_active=True,
    )
    pat1 = Patient(clinic_id=clinic.id, user_id=pat1_user.id, first_name="Ali", last_name="Veli", email="ali@test.com", phone="+905551112233")
    pat2 = Patient(clinic_id=clinic.id, user_id=pat2_user.id, first_name="Zeynep", last_name="Kaya", email="zeynep@test.com", phone="+905552223344")
    db.add_all([doc, pat1, pat2])
    db.commit()


    srv = Service(clinic_id=clinic.id, name="Dolgu", duration_minutes=30, is_active=True)

    room1 = TreatmentRoom(clinic_id=clinic.id, name="Koltuk 1", code="K-01", room_type="POLICLINIC", is_active=True)
    room2 = TreatmentRoom(clinic_id=clinic.id, name="Koltuk 2", code="K-02", room_type="POLICLINIC", is_active=True)
    db.add_all([srv, room1, room2])
    db.commit()

    return {
        "clinic": clinic,
        "admin": admin,
        "doc": doc,
        "pat1": pat1,
        "pat2": pat2,
        "service": srv,
        "room1": room1,
        "room2": room2,
    }


def test_room_occupancy_derived_from_appointments(setup_occupancy_data, test_db):
    data = setup_occupancy_data
    db = test_db

    now_utc = datetime.now(timezone.utc)

    # App 1: IN_TREATMENT in Koltuk 1
    app1 = Appointment(
        clinic_id=data["clinic"].id,
        doctor_id=data["doc"].id,
        patient_id=data["pat1"].id,
        service_id=data["service"].id,
        treatment_room_id=data["room1"].id,
        start_datetime=now_utc - timedelta(minutes=15),
        end_datetime=now_utc + timedelta(minutes=15),
        status=AppointmentStatus.IN_TREATMENT,
        arrived_at=now_utc - timedelta(minutes=30),
        waiting_started_at=now_utc - timedelta(minutes=25),
        treatment_started_at=now_utc - timedelta(minutes=15),
    )

    # App 2: WAITING assigned to Koltuk 2
    app2 = Appointment(
        clinic_id=data["clinic"].id,
        doctor_id=data["doc"].id,
        patient_id=data["pat2"].id,
        service_id=data["service"].id,
        treatment_room_id=data["room2"].id,
        start_datetime=now_utc + timedelta(minutes=10),
        end_datetime=now_utc + timedelta(minutes=40),
        status=AppointmentStatus.WAITING,
        arrived_at=now_utc - timedelta(minutes=10),
        waiting_started_at=now_utc - timedelta(minutes=5),
    )

    db.add_all([app1, app2])
    db.commit()

    board = appointment_operations_service.get_daily_operations_board(db, data["clinic"].id)

    # Verify board structure
    assert len(board.in_treatment) >= 1
    in_t_ids = [a.id for a in board.in_treatment]
    assert app1.id in in_t_ids

    wait_ids = [a.id for a in board.waiting]
    assert app2.id in wait_ids

    # Verify treatment room assignments attached
    app1_resp = next(a for a in board.in_treatment if a.id == app1.id)
    assert app1_resp.treatment_room is not None
    assert app1_resp.treatment_room.id == data["room1"].id

    app2_resp = next(a for a in board.waiting if a.id == app2.id)
    assert app2_resp.treatment_room is not None
    assert app2_resp.treatment_room.id == data["room2"].id


def test_room_unassignment_leaves_room_empty(setup_occupancy_data, test_db):
    data = setup_occupancy_data
    db = test_db

    now_utc = datetime.now(timezone.utc)
    app = Appointment(
        clinic_id=data["clinic"].id,
        doctor_id=data["doc"].id,
        patient_id=data["pat1"].id,
        service_id=data["service"].id,
        treatment_room_id=data["room1"].id,
        start_datetime=now_utc - timedelta(minutes=10),
        end_datetime=now_utc + timedelta(minutes=20),
        status=AppointmentStatus.IN_TREATMENT,
        treatment_started_at=now_utc - timedelta(minutes=10),
    )
    db.add(app)
    db.commit()

    # Unassign room
    appointment_operations_service.assign_treatment_room(
        db, clinic_id=data["clinic"].id, appointment_id=app.id, treatment_room_id=None, current_user=data["admin"]
    )

    db.refresh(app)

    assert app.treatment_room_id is None

    board = appointment_operations_service.get_daily_operations_board(db, data["clinic"].id)
    app_resp = next(a for a in board.in_treatment if a.id == app.id)
    assert app_resp.treatment_room is None
