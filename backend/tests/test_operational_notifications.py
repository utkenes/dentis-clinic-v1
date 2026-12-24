import pytest
from datetime import datetime, date, timedelta, timezone
from app.models.clinic import Clinic, SubscriptionStatus
from app.models.user import User, UserRole
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.schedule import DoctorTimeOff, TimeOffStatus
from app.models.recall_task import ClinicalTask, PriorityLevel
from app.models.inventory import InventoryItem, InventoryCategory, InventoryUnit
from app.models.sterilization import SterilizationCycle, SterilizationCycleStatus
from app.models.dental_lab import DentalLab, LabJob, LabJobType, LabJobStatus
from app.models.notification import Notification
from app.services import task_service, doctor_service, inventory_service, sterilization_service, lab_service
from app.schemas.recall_task import ClinicalTaskCreateInput, ClinicalTaskStatusUpdateInput
from app.schemas.doctor_portal import TimeOffApprovalRequest
from app.schemas.inventory import StockAdjustmentInput
from app.schemas.dental_lab import LabJobStatusUpdateInput


@pytest.fixture
def setup_op_notif_data(test_db):
    db = test_db

    clinic = Clinic(
        name="Op Notif Clinic",
        slug="op-notif-clinic",
        subscription_status=SubscriptionStatus.ACTIVE.value,
        timezone="Europe/Istanbul",
    )
    db.add(clinic)
    db.commit()

    admin_user = User(
        email="admin_op@clinic.com",
        password_hash="hashed_secret",
        role=UserRole.ADMIN,
        clinic_id=clinic.id,
        is_active=True,
    )
    doc_user = User(
        email="doc_op@clinic.com",
        password_hash="hashed_secret",
        role=UserRole.DOCTOR,
        clinic_id=clinic.id,
        is_active=True,
    )
    pat_user = User(
        email="pat_op@clinic.com",
        password_hash="hashed_secret",
        role=UserRole.PATIENT,
        clinic_id=clinic.id,
        is_active=True,
    )
    db.add_all([admin_user, doc_user, pat_user])
    db.commit()

    doctor = Doctor(
        clinic_id=clinic.id,
        user_id=doc_user.id,
        first_name="Serkan",
        last_name="Hekim",
        specialty="General",
        is_active=True,
    )
    patient = Patient(
        clinic_id=clinic.id,
        user_id=pat_user.id,
        first_name="Can",
        last_name="Hasta",
        email="pat_op@clinic.com",
        phone="+905551112233",
    )
    db.add_all([doctor, patient])
    db.commit()

    return {
        "clinic": clinic,
        "admin": admin_user,
        "doc_user": doc_user,
        "doctor": doctor,
        "patient": patient,
    }


def test_task_assignment_notification_trigger_and_idempotency(setup_op_notif_data, test_db):
    data = setup_op_notif_data
    db = test_db

    inp = ClinicalTaskCreateInput(
        patient_id=data["patient"].id,
        assigned_user_id=data["doc_user"].id,
        title="Röntgen İnceleme Görevi",
        priority=PriorityLevel.HIGH,
    )

    task = task_service.create_clinical_task(db, data["clinic"].id, inp, data["admin"])

    # Verify notification created
    notifs = db.query(Notification).filter(
        Notification.clinic_id == data["clinic"].id,
        Notification.user_id == data["doc_user"].id,
        Notification.event_key == f"task:{task.id}:assigned",
    ).all()

    assert len(notifs) == 1
    assert "Röntgen İnceleme Görevi" in notifs[0].body

    # Re-trigger update with same assigned_user_id
    upd = ClinicalTaskStatusUpdateInput(
        assigned_user_id=data["doc_user"].id,
        status=task.status,
    )
    task_service.update_clinical_task_status(db, data["clinic"].id, task.id, upd, data["admin"])

    # Duplicate notification MUST NOT be created
    notifs_2 = db.query(Notification).filter(
        Notification.clinic_id == data["clinic"].id,
        Notification.user_id == data["doc_user"].id,
        Notification.event_key == f"task:{task.id}:assigned",
    ).all()

    assert len(notifs_2) == 1


def test_doctor_time_off_review_notifies_doctor(setup_op_notif_data, test_db):
    data = setup_op_notif_data
    db = test_db

    now_utc = datetime.now(timezone.utc)
    to = DoctorTimeOff(
        clinic_id=data["clinic"].id,
        doctor_id=data["doctor"].id,
        start_datetime=now_utc + timedelta(days=5),
        end_datetime=now_utc + timedelta(days=6),
        reason="Yıllık İzin",
        status=TimeOffStatus.PENDING,
    )
    db.add(to)
    db.commit()

    # Review as APPROVED
    doctor_service.review_admin_time_off_request(
        db=db,
        clinic_id=data["clinic"].id,
        request_id=to.id,
        reviewer_user=data["admin"],
        new_status=TimeOffStatus.APPROVED,
        rejection_reason=None,
    )

    notif = db.query(Notification).filter(
        Notification.clinic_id == data["clinic"].id,
        Notification.user_id == data["doc_user"].id,
        Notification.event_key == f"doctor_time_off:{to.id}:approved",
    ).first()

    assert notif is not None
    assert "onaylandı" in notif.body.lower()


def test_inventory_boundary_notifications(setup_op_notif_data, test_db):
    data = setup_op_notif_data
    db = test_db

    item = InventoryItem(
        clinic_id=data["clinic"].id,
        name="Lidokain Anestezi",
        category=InventoryCategory.ANESTHETIC,
        unit=InventoryUnit.CARTRIDGE,
        minimum_stock_level=10.0,
        current_stock=15.0,
        is_active=True,
    )
    db.add(item)
    db.commit()

    # Adjust stock down to 8 (low stock boundary crossed)
    adj = StockAdjustmentInput(quantity=7.0, direction="OUT", reason="Muayene kullanımı")
    inventory_service.record_stock_adjustment(db, data["clinic"].id, data["admin"], item.id, adj)

    notif_low = db.query(Notification).filter(
        Notification.clinic_id == data["clinic"].id,
        Notification.event_key == f"inventory_item:{item.id}:low_stock",
    ).first()

    assert notif_low is not None
    assert "minimum stok" in notif_low.body.lower()

    # Adjust stock down to 0 (out of stock boundary crossed)
    adj_zero = StockAdjustmentInput(quantity=8.0, direction="OUT", reason="Son kalan stok imhası")
    inventory_service.record_stock_adjustment(db, data["clinic"].id, data["admin"], item.id, adj_zero)

    notif_out = db.query(Notification).filter(
        Notification.clinic_id == data["clinic"].id,
        Notification.event_key == f"inventory_item:{item.id}:out_of_stock",
    ).first()

    assert notif_out is not None
    assert "tükendi" in notif_out.body.lower()


def test_sterilization_failure_notifies_staff(setup_op_notif_data, test_db):
    data = setup_op_notif_data
    db = test_db

    cycle = SterilizationCycle(
        clinic_id=data["clinic"].id,
        cycle_code="CYC-FAIL-001",
        device_name="Autoclave #1",
        status=SterilizationCycleStatus.RUNNING,
        started_at=datetime.now(),
        created_by_user_id=data["admin"].id,
    )
    db.add(cycle)
    db.commit()

    sterilization_service.fail_sterilization_cycle(db, data["clinic"].id, data["admin"], cycle.id)

    notif = db.query(Notification).filter(
        Notification.clinic_id == data["clinic"].id,
        Notification.user_id == data["admin"].id,
        Notification.event_key == f"sterilization_cycle:{cycle.id}:failed",
    ).first()

    assert notif is not None
    assert "başarısız oldu" in notif.body.lower()


def test_lab_job_ready_notifies_doctor(setup_op_notif_data, test_db):
    data = setup_op_notif_data
    db = test_db

    lab = DentalLab(
        clinic_id=data["clinic"].id,
        name="Test Lab",
        is_active=True,
    )
    db.add(lab)
    db.commit()

    job = LabJob(
        clinic_id=data["clinic"].id,
        patient_id=data["patient"].id,
        doctor_id=data["doctor"].id,
        lab_id=lab.id,
        job_type=LabJobType.CROWN,
        status=LabJobStatus.QUALITY_CHECK,
        created_by_user_id=data["admin"].id,
    )
    db.add(job)
    db.commit()

    upd = LabJobStatusUpdateInput(status=LabJobStatus.READY_FOR_PATIENT)
    lab_service.update_lab_job_status(db, data["clinic"].id, job.id, upd, data["admin"])

    notif = db.query(Notification).filter(
        Notification.clinic_id == data["clinic"].id,
        Notification.user_id == data["doc_user"].id,
        Notification.event_key == f"lab_job:{job.id}:ready_for_patient_doc",
    ).first()

    assert notif is not None
    assert "hazır" in notif.body.lower()
