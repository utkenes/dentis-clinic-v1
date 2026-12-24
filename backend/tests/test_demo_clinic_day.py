import pytest
from datetime import date, datetime, timezone
from seed_demo_data import seed_rich_demo_data
from app.models.clinic import Clinic
from app.models.appointment import Appointment, AppointmentStatus
from app.models.treatment_room import TreatmentRoom
from app.models.inventory import InventoryItem, InventoryLot, StockMovement
from app.models.sterilization import InstrumentSet, SterilizationCycle, InstrumentSetStatus, SterilizationCycleStatus
from app.models.dental_lab import DentalLab, LabJob, LabJobStatus


def test_seed_rich_demo_data_10_patient_clinic_day(test_db):
    """
    Verifies that seed_rich_demo_data generates a realistic 10-patient daily clinic day for today,
    3 active treatment chairs, instrument sets, sterilization cycles, labs, inventory items, and material usages.
    """
    seed_rich_demo_data(test_db)

    clinic = test_db.query(Clinic).filter(Clinic.registration_code == "DENTIS-BALD-2026").first()
    assert clinic is not None

    # 1. 10 Daily Appointments for Today
    today_start = datetime.combine(date.today(), datetime.min.time()).replace(tzinfo=timezone.utc)
    today_end = datetime.combine(date.today(), datetime.max.time()).replace(tzinfo=timezone.utc)

    today_apps = (
        test_db.query(Appointment)
        .filter(
            Appointment.clinic_id == clinic.id,
            Appointment.start_datetime >= today_start,
            Appointment.start_datetime <= today_end,
        )
        .all()
    )
    assert len(today_apps) >= 10

    # Status distribution checks
    statuses = [a.status for a in today_apps]
    assert AppointmentStatus.COMPLETED in statuses
    assert AppointmentStatus.IN_TREATMENT in statuses
    assert AppointmentStatus.WAITING in statuses
    assert AppointmentStatus.ARRIVED in statuses
    assert AppointmentStatus.CONFIRMED in statuses
    assert AppointmentStatus.NO_SHOW in statuses

    # 2. Treatment Chairs / Rooms
    rooms = test_db.query(TreatmentRoom).filter(TreatmentRoom.clinic_id == clinic.id, TreatmentRoom.is_active == True).all()
    assert len(rooms) >= 3
    room_names = [r.name for r in rooms]
    assert "Koltuk 1" in room_names
    assert "Koltuk 2" in room_names
    assert "Cerrahi Oda" in room_names or "Koltuk 3" in room_names or len(room_names) >= 3

    # IN_TREATMENT appointment MUST have assigned room
    in_treatment_apps = [a for a in today_apps if a.status == AppointmentStatus.IN_TREATMENT]
    assert len(in_treatment_apps) >= 1
    for app in in_treatment_apps:
        assert app.treatment_room_id is not None

    # 3. Instrument Sets (10 Sets)
    sets = test_db.query(InstrumentSet).filter(InstrumentSet.clinic_id == clinic.id).all()
    assert len(sets) >= 10
    set_statuses = {s.status for s in sets}
    assert InstrumentSetStatus.STERILE_READY in set_statuses
    assert InstrumentSetStatus.IN_USE in set_statuses
    assert InstrumentSetStatus.USED_DIRTY in set_statuses
    assert InstrumentSetStatus.AWAITING_STERILIZATION in set_statuses
    assert InstrumentSetStatus.STERILIZING in set_statuses
    assert InstrumentSetStatus.OUT_OF_SERVICE in set_statuses

    # 4. Sterilization Cycles (COMPLETED, RUNNING, FAILED)
    cycles = test_db.query(SterilizationCycle).filter(SterilizationCycle.clinic_id == clinic.id).all()
    cycle_statuses = {c.status for c in cycles}
    assert SterilizationCycleStatus.COMPLETED in cycle_statuses
    assert SterilizationCycleStatus.RUNNING in cycle_statuses
    assert SterilizationCycleStatus.FAILED in cycle_statuses

    # 5. Dental Labs & Overdue Lab Job
    labs = test_db.query(DentalLab).filter(DentalLab.clinic_id == clinic.id).all()
    assert len(labs) >= 3
    active_labs = [l for l in labs if l.is_active]
    inactive_labs = [l for l in labs if not l.is_active]
    assert len(active_labs) >= 2
    assert len(inactive_labs) >= 1

    jobs = test_db.query(LabJob).filter(LabJob.clinic_id == clinic.id).all()
    assert len(jobs) >= 3

    # Overdue job check
    overdue_jobs = [j for j in jobs if j.expected_return_date and j.expected_return_date < date.today() and j.status not in (LabJobStatus.DELIVERED, LabJobStatus.CANCELLED)]
    assert len(overdue_jobs) >= 1

    # 6. Inventory Items & Warnings
    inv_items = test_db.query(InventoryItem).filter(InventoryItem.clinic_id == clinic.id).all()
    assert len(inv_items) >= 20

    low_stock = [i for i in inv_items if i.minimum_stock_level is not None and i.current_stock <= i.minimum_stock_level and i.current_stock > 0]
    out_of_stock = [i for i in inv_items if i.current_stock == 0]
    assert len(low_stock) >= 1
    assert len(out_of_stock) >= 1


def test_seed_rich_demo_data_idempotency(test_db):
    """
    Executing seed_rich_demo_data twice sequentially must remain idempotent and not duplicate data.
    """
    seed_rich_demo_data(test_db)
    count_apps_1 = test_db.query(Appointment).count()
    count_rooms_1 = test_db.query(TreatmentRoom).count()
    count_sets_1 = test_db.query(InstrumentSet).count()
    count_cycles_1 = test_db.query(SterilizationCycle).count()
    count_labs_1 = test_db.query(DentalLab).count()
    count_inv_1 = test_db.query(InventoryItem).count()

    # Re-run seed
    seed_rich_demo_data(test_db)
    count_apps_2 = test_db.query(Appointment).count()
    count_rooms_2 = test_db.query(TreatmentRoom).count()
    count_sets_2 = test_db.query(InstrumentSet).count()
    count_cycles_2 = test_db.query(SterilizationCycle).count()
    count_labs_2 = test_db.query(DentalLab).count()
    count_inv_2 = test_db.query(InventoryItem).count()

    assert count_apps_1 == count_apps_2
    assert count_rooms_1 == count_rooms_2
    assert count_sets_1 == count_sets_2
    assert count_cycles_1 == count_cycles_2
    assert count_labs_1 == count_labs_2
    assert count_inv_1 == count_inv_2
