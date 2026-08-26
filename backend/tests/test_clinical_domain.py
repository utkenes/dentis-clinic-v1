"""
Phase 11: Clinical Patient Record, Odontogram & Treatment Planning Tests.
"""

import pytest
from app.core.security import erisim_tokeni_olustur
from app.models.audit_log import AuditLog
from app.models.clinical import ToothFinding, TreatmentPlan, TreatmentPlanItem, ClinicalProcedure, ClinicalNote


def token_header_al(user):
    token = erisim_tokeni_olustur(veri={"sub": str(user.id), "role": user.role.value, "clinic_id": user.clinic_id})
    return {"Authorization": f"Bearer {token}"}


def test_clinical_record_lazy_creation_and_rbac(client, test_db, ornek_kullanicilar):
    """
    1. Test: ClinicalRecord is created on demand for authorized admin/staff.
       Cross-clinic or patient access is denied.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    admin_b = ornek_kullanicilar["admin_b"]
    patient_user = ornek_kullanicilar["hasta_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    # Authorized admin_a gets record
    resp = client.get(f"/api/v1/admin/patients/{hasta_a_prof.id}/clinical-record", headers=token_header_al(admin_a))
    assert resp.status_code == 200
    data = resp.json()
    assert data["patient_id"] == hasta_a_prof.id
    assert data["clinic_id"] == admin_a.clinic_id

    # Cross-clinic admin_b receives 403 Forbidden
    resp_b = client.get(f"/api/v1/admin/patients/{hasta_a_prof.id}/clinical-record", headers=token_header_al(admin_b))
    assert resp_b.status_code == 403

    # Patient user receives 403 Forbidden
    resp_pat = client.get(f"/api/v1/admin/patients/{hasta_a_prof.id}/clinical-record", headers=token_header_al(patient_user))
    assert resp_pat.status_code == 403


def test_odontogram_findings_validation_and_crud(client, test_db, ornek_kullanicilar):
    """
    2. Test: Odontogram tooth finding CRUD, FDI tooth validation, and audit logging.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]
    headers = token_header_al(admin_a)

    # Invalid FDI tooth number (e.g., 99)
    bad_payload = {
        "tooth_number": 99,
        "finding_type": "caries",
        "surface": "occlusal",
    }
    res_bad = client.post(f"/api/v1/admin/patients/{hasta_a_prof.id}/odontogram/findings", json=bad_payload, headers=headers)
    assert res_bad.status_code == 422

    # Valid FDI tooth 16 finding
    good_payload = {
        "tooth_number": 16,
        "finding_type": "caries",
        "surface": "occlusal",
        "notes": "Derin çürük tespit edildi."
    }
    res_ok = client.post(f"/api/v1/admin/patients/{hasta_a_prof.id}/odontogram/findings", json=good_payload, headers=headers)
    assert res_ok.status_code == 201
    finding_data = res_ok.json()
    finding_id = finding_data["id"]
    assert finding_data["tooth_number"] == 16
    assert finding_data["finding_type"] == "caries"
    assert finding_data["surface"] == "occlusal"

    # Get findings
    res_list = client.get(f"/api/v1/admin/patients/{hasta_a_prof.id}/odontogram", headers=headers)
    assert res_list.status_code == 200
    assert len(res_list.json()) >= 1

    # Update finding
    patch_payload = {"notes": "Güncellenmiş not: Dolgu yapılması planlandı."}
    res_patch = client.patch(f"/api/v1/admin/patients/{hasta_a_prof.id}/odontogram/findings/{finding_id}", json=patch_payload, headers=headers)
    assert res_patch.status_code == 200
    assert res_patch.json()["notes"] == patch_payload["notes"]

    # Verify Audit log
    audit = test_db.query(AuditLog).filter(
        AuditLog.clinic_id == admin_a.clinic_id,
        AuditLog.action == "odontogram.finding.created"
    ).first()
    assert audit is not None


def test_treatment_plan_item_lifecycle_and_rule1(client, test_db, ornek_kullanicilar):
    """
    3. Test (Rule 1): Transitioning a TreatmentPlanItem to COMPLETED directly updates ONLY item status
       and does NOT fabricate a ClinicalProcedure record as a hidden side effect.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]
    headers = token_header_al(admin_a)

    # 1. Create Treatment Plan
    plan_payload = {
        "title": "Kanal Tedavisi ve Dolgu Planı",
        "description": "16 numaralı diş için kanal tedavisi.",
        "items": [
            {
                "tooth_number": 16,
                "procedure_name": "Kanal Tedavisi",
                "estimated_cost": 1500.00,
                "sequence_order": 1
            }
        ]
    }
    res_plan = client.post(f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans", json=plan_payload, headers=headers)
    assert res_plan.status_code == 201
    plan_data = res_plan.json()
    plan_id = plan_data["id"]
    item_id = plan_data["items"][0]["id"]
    assert plan_data["items"][0]["status"] == "PLANNED"

    # Count clinical procedures before status update
    procs_before = test_db.query(ClinicalProcedure).filter(ClinicalProcedure.patient_id == hasta_a_prof.id).count()

    # 2. Transition item status PLANNED -> APPROVED -> IN_PROGRESS -> COMPLETED
    res_appr = client.patch(f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans/{plan_id}/items/{item_id}", json={"status": "APPROVED"}, headers=headers)
    assert res_appr.status_code == 200
    assert res_appr.json()["status"] == "APPROVED"

    res_prog = client.patch(f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans/{plan_id}/items/{item_id}", json={"status": "IN_PROGRESS"}, headers=headers)
    assert res_prog.status_code == 200
    assert res_prog.json()["status"] == "IN_PROGRESS"

    res_comp = client.patch(f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans/{plan_id}/items/{item_id}", json={"status": "COMPLETED"}, headers=headers)
    assert res_comp.status_code == 200
    assert res_comp.json()["status"] == "COMPLETED"

    # MANDATORY RULE 1 CHECK:
    # No ClinicalProcedure record should have been auto-generated!
    procs_after = test_db.query(ClinicalProcedure).filter(ClinicalProcedure.patient_id == hasta_a_prof.id).count()
    assert procs_after == procs_before, "Rule 1 failure: Completing a plan item alone must NOT fabricate a ClinicalProcedure"


def test_explicit_clinical_procedure_and_linked_item(client, test_db, ornek_kullanicilar):
    """
    4. Test (Rule 1 Linked): Recording an explicit ClinicalProcedure linked to a treatment item
       creates a ClinicalProcedure record and advances the linked item to COMPLETED.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]
    headers = token_header_al(admin_a)

    # 1. Create Treatment Plan with item
    res_plan = client.post(
        f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans",
        json={"title": "Kompozit Dolgu Planı", "items": [{"tooth_number": 24, "procedure_name": "Kompozit Dolgu"}]},
        headers=headers
    )
    plan_data = res_plan.json()
    item_id = plan_data["items"][0]["id"]
    assert plan_data["items"][0]["status"] == "PLANNED"

    # 2. Record explicit procedure linked to item
    proc_payload = {
        "treatment_plan_item_id": item_id,
        "tooth_number": 24,
        "procedure_name": "Kompozit Dolgu Tamamlandı",
        "notes": "Başarıyla uygulandı."
    }
    res_proc = client.post(f"/api/v1/admin/patients/{hasta_a_prof.id}/procedures", json=proc_payload, headers=headers)
    assert res_proc.status_code == 201
    proc_data = res_proc.json()
    assert proc_data["treatment_plan_item_id"] == item_id

    # Check linked item is now COMPLETED
    res_item = client.get(f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans/{plan_data['id']}", headers=headers)
    assert res_item.status_code == 200
    assert res_item.json()["items"][0]["status"] == "COMPLETED"


def test_treatment_plan_item_deletion_protection_rule2(client, test_db, ornek_kullanicilar):
    """
    5. Test (Rule 2): Treatment plan items cannot be deleted if in APPROVED/IN_PROGRESS/COMPLETED status
       or referenced by a ClinicalProcedure. Only PLANNED unreferenced items can be physically deleted.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]
    headers = token_header_al(admin_a)

    # 1. Create plan with 2 items
    res_plan = client.post(
        f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans",
        json={
            "title": "Çoklu Diş Tedavisi",
            "items": [
                {"tooth_number": 11, "procedure_name": "Beyazlatma"},
                {"tooth_number": 12, "procedure_name": "Estetik Dolgu"}
            ]
        },
        headers=headers
    )
    plan_data = res_plan.json()
    plan_id = plan_data["id"]
    item1_id = plan_data["items"][0]["id"]
    item2_id = plan_data["items"][1]["id"]

    # Item 1 is PLANNED -> DELETE succeeds
    res_del1 = client.delete(f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans/{plan_id}/items/{item1_id}", headers=headers)
    assert res_del1.status_code == 204

    # Approve Item 2
    client.patch(f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans/{plan_id}/items/{item2_id}", json={"status": "APPROVED"}, headers=headers)

    # MANDATORY RULE 2 CHECK: Item 2 in APPROVED status CANNOT be deleted
    res_del2 = client.delete(f"/api/v1/admin/patients/{hasta_a_prof.id}/treatment-plans/{plan_id}/items/{item2_id}", headers=headers)
    assert res_del2.status_code == 400
    assert "Silinemez" in res_del2.json()["detail"]


def test_clinical_notes_and_history_aggregation(client, test_db, ornek_kullanicilar):
    """
    6. Test: Clinical notes creation and chronological history timeline aggregation.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]
    headers = token_header_al(admin_a)

    # 1. Add Note
    note_payload = {
        "note_type": "EXAMINATION",
        "content": "Hasta diş ağrısı şikayeti ile başvurdu. Muayenede 16 numaralı dişte derin çürük gözlendi."
    }
    res_note = client.post(f"/api/v1/admin/patients/{hasta_a_prof.id}/clinical-notes", json=note_payload, headers=headers)
    assert res_note.status_code == 201
    assert res_note.json()["note_type"] == "EXAMINATION"

    # 2. Get Clinical History
    res_hist = client.get(f"/api/v1/admin/patients/{hasta_a_prof.id}/clinical-history", headers=headers)
    assert res_hist.status_code == 200
    hist_data = res_hist.json()
    assert "items" in hist_data
    assert len(hist_data["items"]) >= 1

    # Check item types presence
    item_types = [item["type"] for item in hist_data["items"]]
    assert "note" in item_types
