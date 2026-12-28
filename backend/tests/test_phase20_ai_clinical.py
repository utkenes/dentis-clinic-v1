"""
Phase 20: AI Radyoloji (CLAHE + Morfolojik Çürük Tespiti), Otomatik Odontogram Aktarımı
ve Hasta Profili Duyarlı Muayene Öncesi/Sonrası Klinik Triyaj Asistanı Testleri.
"""

from datetime import datetime, timezone

from app.core.security import erisim_tokeni_olustur
from app.models.appointment import Appointment, AppointmentStatus
from app.models.clinical import ClinicalProcedure, ClinicalRecord, ToothFinding
from app.models.doctor import Doctor
from app.models.patient_intake import IntakeStatus, PatientIntake
from app.models.service import Service
from app.services.ai_caries_service import generate_sample_radiograph_bytes


def _auth_header(user):
    token = erisim_tokeni_olustur(
        veri={
            "sub": str(user.id),
            "role": user.role.value,
            "clinic_id": user.clinic_id,
            "auth_version": getattr(user, "auth_version", 1),
        }
    )
    return {"Authorization": f"Bearer {token}"}


def test_ai_radiology_presets_and_multipart_caries_analysis(client, ornek_kullanicilar):
    """
    1. Gerçek OpenCV CLAHE + Black-Hat + NMS boru hattının hem hazır kalibrasyon
       röntgenlerinde hem de multipart dosya yüklemesinde çürük tespit ettiğini doğrular.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    headers = _auth_header(admin_a)

    presets_resp = client.get("/api/v1/ai/radiology/presets", headers=headers)
    assert presets_resp.status_code == 200
    presets = presets_resp.json()
    assert len(presets) >= 3

    # Hazır röntgen analizi
    preset_run = client.post(
        "/api/v1/ai/radiology/analyze-preset/panoramic_deep_pulpitis",
        headers=headers,
    )
    assert preset_run.status_code == 200
    payload = preset_run.json()
    assert payload["raw_image_data_url"].startswith("data:image/png;base64,")
    analysis = payload["analysis"]
    assert analysis["caries_count"] >= 1
    assert analysis["quality_metrics"]["modality"] == "xray_radiograph"
    assert analysis["clahe_image_data_url"].startswith("data:image/png;base64,")
    assert analysis["heatmap_image_data_url"].startswith("data:image/png;base64,")
    assert analysis["annotated_image_data_url"].startswith("data:image/png;base64,")

    # Multipart gerçek PNG yükleme analizi
    sample_png = generate_sample_radiograph_bytes("bitewing_molar_caries")
    upload_resp = client.post(
        "/api/v1/ai/radiology/analyze",
        headers=headers,
        files={"file": ("bitewing.png", sample_png, "image/png")},
        data={"sensitivity": "0.55"},
    )
    assert upload_resp.status_code == 200
    up_data = upload_resp.json()
    assert up_data["caries_count"] >= 1
    assert len(up_data["detections"]) >= 1
    first_det = up_data["detections"][0]
    assert 11 <= first_det["estimated_tooth_number"] <= 48
    assert 0.5 <= first_det["confidence"] <= 1.0


def test_apply_ai_detection_to_odontogram_and_tenant_isolation(client, ornek_kullanicilar):
    """
    2. Doktor/personelin onayladığı AI çürük bulgusunun doğrudan hastanın Odontogram
       kaydına yazıldığını ve farklı klinik erişiminin 403 ile engellendiğini doğrular.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    admin_b = ornek_kullanicilar["admin_b"]
    hasta_a = ornek_kullanicilar["hasta_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    apply_body = {
        "tooth_number": 36,
        "finding_type": "caries",
        "surface": "occlusal",
        "confidence": 0.91,
        "severity_label_tr": "Derin Dentin Çürüğü / Pulpa Riski (D2-D3)",
        "recommended_procedure": "Kanal Tedavisi (Endodonti)",
    }

    # Farklı klinik 403 almalı
    forbidden_clinic = client.post(
        f"/api/v1/ai/patients/{hasta_a_prof.id}/apply-finding",
        json=apply_body,
        headers=_auth_header(admin_b),
    )
    assert forbidden_clinic.status_code == 403

    # Hasta kendi Odontogram'ına bulgu yazamamalı (403)
    forbidden_patient = client.post(
        f"/api/v1/ai/patients/{hasta_a_prof.id}/apply-finding",
        json=apply_body,
        headers=_auth_header(hasta_a),
    )
    assert forbidden_patient.status_code == 403

    # Yetkili personel/doktor onayladığında 201 dönmeli ve Odontogram'da görünmeli
    ok_resp = client.post(
        f"/api/v1/ai/patients/{hasta_a_prof.id}/apply-finding",
        json=apply_body,
        headers=_auth_header(admin_a),
    )
    assert ok_resp.status_code == 201
    finding = ok_resp.json()
    assert finding["tooth_number"] == 36
    assert finding["finding_type"] == "caries"
    assert "91%" in finding["notes"] or "%91" in finding["notes"]

    odontogram_resp = client.get(
        f"/api/v1/admin/patients/{hasta_a_prof.id}/odontogram",
        headers=_auth_header(admin_a),
    )
    assert odontogram_resp.status_code == 200
    teeth = [f["tooth_number"] for f in odontogram_resp.json()]
    assert 36 in teeth


def test_profile_aware_pre_and_post_visit_clinical_assistant(client, test_db, ornek_kullanicilar):
    """
    3. Hasta profili (isim, Odontogram aktif çürüğü, Penisilin alerjisi ve yapılan çekim işlemi)
       ile muayene öncesi (PRE_VISIT) ve muayene sonrası (POST_VISIT) triyaj asistanını doğrular.
    """
    hasta_a_user = ornek_kullanicilar["hasta_a"]
    hasta_b_user = ornek_kullanicilar["hasta_b"]
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    # Hastaya aktif #16 çürük, Penisilin alerjisi ve #48 Cerrahi Diş Çekimi geçmişi ekle
    rec = ClinicalRecord(clinic_id=hasta_a_prof.clinic_id, patient_id=hasta_a_prof.id)
    test_db.add(rec)
    test_db.flush()

    test_db.add(
        ToothFinding(
            clinic_id=hasta_a_prof.clinic_id,
            patient_id=hasta_a_prof.id,
            clinical_record_id=rec.id,
            tooth_number=16,
            finding_type="caries",
            surface="occlusal",
            notes="Derin oklüzal çürük",
            created_by_user_id=admin_a.id,
        )
    )
    test_db.add(
        ClinicalProcedure(
            clinic_id=hasta_a_prof.clinic_id,
            patient_id=hasta_a_prof.id,
            clinical_record_id=rec.id,
            tooth_number=48,
            procedure_name="Cerrahi 20 Yaş Diş Çekimi",
            performed_at=datetime.now(timezone.utc),
            performed_by_user_id=admin_a.id,
        )
    )

    doc = Doctor(
        clinic_id=hasta_a_prof.clinic_id,
        first_name="Selin",
        last_name="Kaya",
        specialty="Cerrahi",
        is_active=True,
    )
    srv = Service(
        clinic_id=hasta_a_prof.clinic_id,
        name="Muayene",
        duration_minutes=30,
        is_active=True,
    )
    test_db.add_all([doc, srv])
    test_db.flush()

    app_row = Appointment(
        clinic_id=hasta_a_prof.clinic_id,
        patient_id=hasta_a_prof.id,
        doctor_id=doc.id,
        service_id=srv.id,
        start_datetime=datetime.now(timezone.utc),
        end_datetime=datetime.now(timezone.utc),
        status=AppointmentStatus.CONFIRMED,
    )
    test_db.add(app_row)
    test_db.flush()

    test_db.add(
        PatientIntake(
            clinic_id=hasta_a_prof.clinic_id,
            patient_id=hasta_a_prof.id,
            appointment_id=app_row.id,
            status=IntakeStatus.COMPLETED,
            allergies="Penisilin Alerjisi",
            medical_history="Tip 2 Diyabet",
        )
    )
    test_db.commit()

    # A) Muayene Öncesi (PRE_VISIT): Gece zonklayan ağrı + şişlik + AI derin çürük
    pre_resp = client.post(
        "/api/v1/ai/patient/assistant",
        headers=_auth_header(hasta_a_user),
        json={
            "mode": "PRE_VISIT",
            "message": "Gece uykudan uyandıran zonklama ve yanağımda hafif şişlik var",
            "pain_scale": 8,
            "attached_caries_count": 1,
            "attached_highest_severity": "D2_D3_DEEP_PULPAL",
        },
    )
    assert pre_resp.status_code == 200
    pre_data = pre_resp.json()
    assert pre_data["urgency_score"] >= 75
    assert pre_data["triage_level"] == "EMERGENCY_IMMEDIATE"
    assert "Ali Can" in pre_data["assistant_reply_tr"]
    assert 16 in pre_data["patient_context"]["active_caries_teeth"]
    assert any("Penisilin" in flag for flag in pre_data["red_flag_alerts"])

    # B) Muayene Sonrası (POST_VISIT): Çekim sonrası durmayan kanama
    post_resp = client.post(
        "/api/v1/ai/patient/assistant",
        headers=_auth_header(hasta_a_user),
        json={
            "mode": "POST_VISIT",
            "message": "Çekim yerimde kanama durmuyor, tükürdükçe kan geliyor",
            "pain_scale": 6,
        },
    )
    assert post_resp.status_code == 200
    post_data = post_resp.json()
    assert post_data["urgency_score"] >= 65
    assert any("gazlı bez" in flag.lower() for flag in post_data["red_flag_alerts"])
    assert any("Diş #48" in p for p in post_data["patient_context"]["recent_procedures"])

    # C) Başka bir hasta (Hasta B) Hasta A'nın patient_id'sini sorgulayamamalı (403)
    cross_resp = client.get(
        f"/api/v1/ai/patient/clinical-context?patient_id={hasta_a_prof.id}",
        headers=_auth_header(hasta_b_user),
    )
    assert cross_resp.status_code == 403

    # D) Phase 21: Kalıcı Triyaj Geçmişi (AiTriageLog) hekim tarafından görüntülenip incelendi işaretlenebilmeli
    logs_resp = client.get(
        f"/api/v1/ai/patients/{hasta_a_prof.id}/triage-logs",
        headers=_auth_header(admin_a),
    )
    assert logs_resp.status_code == 200
    logs = logs_resp.json()
    assert len(logs) >= 2
    assert logs[0]["mode"] == "POST_VISIT"
    assert logs[0]["is_reviewed_by_doctor"] is False

    review_resp = client.patch(
        f"/api/v1/ai/triage-logs/{logs[0]['id']}/review",
        headers=_auth_header(admin_a),
    )
    assert review_resp.status_code == 200
    assert review_resp.json()["is_reviewed_by_doctor"] is True


def test_phase21_ai_priority_scheduled_treatment_plan_generator(client, ornek_kullanicilar):
    """
    4. Çoklu AI çürük bulgularının klinik öncelik algoritmasıyla (Faz I Endodonti #36 ->
       Faz II Restoratif #15 -> Faz III Koruyucu #44) doğru sırayla Tedavi Planına ve
       Odontogram'a dönüştürüldüğünü doğrular.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    # Karışık sırayla (önce E1 mine, sonra D1 dentin, en son D2-D3 derin pulpal) gönderiyoruz
    gen_resp = client.post(
        f"/api/v1/ai/patients/{hasta_a_prof.id}/generate-treatment-plan",
        headers=_auth_header(admin_a),
        json={
            "sync_odontogram_findings": True,
            "detections": [
                {
                    "tooth_number": 44,
                    "finding_type": "caries",
                    "surface": "occlusal",
                    "severity_code": "E1_E2_ENAMEL",
                    "confidence": 0.78,
                },
                {
                    "tooth_number": 15,
                    "finding_type": "caries",
                    "surface": "distal",
                    "severity_code": "D1_SUPERFICIAL_DENTIN",
                    "confidence": 0.85,
                },
                {
                    "tooth_number": 36,
                    "finding_type": "caries",
                    "surface": "occlusal",
                    "severity_code": "D2_D3_DEEP_PULPAL",
                    "confidence": 0.94,
                },
            ],
        },
    )
    assert gen_resp.status_code == 201
    plan_data = gen_resp.json()
    assert plan_data["scheduled_items_count"] == 3
    assert plan_data["created_findings_count"] == 3
    assert plan_data["total_estimated_cost"] > 0

    # 1. sırada mutlaka en acil olan #36 (D2-D3 Pulpa/Kanal), son sırada #44 (E1-E2 Koruyucu) olmalı!
    steps = plan_data["steps"]
    assert [s["tooth_number"] for s in steps] == [36, 15, 44]
    assert "Faz I" in steps[0]["clinical_phase_tr"]
    assert "Faz III" in steps[2]["clinical_phase_tr"]


def test_phase22_watershed_segmentation_intraoral_rgb_and_miou_benchmark(client, ornek_kullanicilar):
    """
    5. Phase 22: Watershed diş kuronu segmentasyonu, ICDAS II evrelemesi, pulpa yakınlığı,
       renkli ağız içi fotoğraf (intraoral_photo) tespiti ve Ground-Truth mIoU/F1 benchmark
       doğrulaması.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    headers = _auth_header(admin_a)

    # A) Renkli Ağız İçi Fotoğraf (intraoral_occlusal_caries) analizi
    intra_resp = client.post(
        "/api/v1/ai/radiology/analyze-preset/intraoral_occlusal_caries",
        headers=headers,
    )
    assert intra_resp.status_code == 200
    intra_analysis = intra_resp.json()["analysis"]
    assert intra_analysis["quality_metrics"]["modality"] == "intraoral_photo"
    assert intra_analysis["quality_metrics"]["segmented_crown_count"] >= 8
    assert intra_analysis["segmentation_image_data_url"].startswith("data:image/png;base64,")
    assert intra_analysis["caries_count"] >= 1
    first_lesion = intra_analysis["detections"][0]
    assert 1 <= first_lesion["icdas_score"] <= 6
    assert first_lesion["pulp_proximity_percent"] > 0

    # B) Ground-Truth mIoU / Precision / Recall / F1 Benchmark Raporu
    bench_resp = client.get("/api/v1/ai/radiology/benchmark?iou_threshold=0.35", headers=headers)
    assert bench_resp.status_code == 200
    bench = bench_resp.json()
    assert bench["total_cases"] == 8
    assert bench["total_ground_truth_lesions"] >= 16
    assert bench["recall_percent"] >= 80.0
    assert bench["precision_percent"] >= 80.0
    assert bench["f1_score_percent"] >= 80.0
    assert bench["mean_iou_percent"] >= 45.0


def test_phase23_persistent_radiology_archive_and_global_doctor_triage_queue(
    client, ornek_kullanicilar
):
    """
    6. Phase 23: Hasta dosyasına bağlı AI röntgen taramalarının kalıcı arşivlenmesi,
       boylamsal lezyon ilerleme (progression) karşılaştırması ve klinik genelindeki
       merkezi incelenmemiş doktor triyaj kuyruğu (GET /api/v1/ai/triage-queue) testi.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    admin_b = ornek_kullanicilar["admin_b"]
    hasta_a_user = ornek_kullanicilar["hasta_a"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    # 1) İlk tarama (2 çürüklü bitewing) -> Hasta arşivine kaydedilmeli
    r1 = client.post(
        f"/api/v1/ai/radiology/analyze-preset/bitewing_molar_caries?patient_id={hasta_a_prof.id}",
        headers=_auth_header(admin_a),
    )
    assert r1.status_code == 200

    # 2) İkinci tarama (3 çürüklü multi_caries_screening) -> İlerleme uyarısı üretmeli
    r2 = client.post(
        "/api/v1/ai/radiology/analyze-preset/multi_caries_screening",
        headers=_auth_header(hasta_a_user),
    )
    assert r2.status_code == 200

    scans_resp = client.get(
        f"/api/v1/ai/radiology/scans?patient_id={hasta_a_prof.id}",
        headers=_auth_header(admin_a),
    )
    assert scans_resp.status_code == 200
    scans = scans_resp.json()
    assert len(scans) >= 2
    assert scans[0]["caries_count"] >= scans[1]["caries_count"]
    assert scans[0]["progression_note_tr"] is not None
    assert "bazal" in scans[-1]["progression_note_tr"].lower()

    # Farklı klinik hastanın radyoloji arşivini okuyamamalı (403)
    forbidden_scans = client.get(
        f"/api/v1/ai/radiology/scans?patient_id={hasta_a_prof.id}",
        headers=_auth_header(admin_b),
    )
    assert forbidden_scans.status_code == 403

    # 3) Hasta düşük ve yüksek aciliyetli iki triyaj mesajı gönderir -> Doktor kuyruğunda yüksek aciliyet en üstte gelir
    client.post(
        "/api/v1/ai/patient/assistant",
        headers=_auth_header(hasta_a_user),
        json={
            "mode": "PRE_VISIT",
            "message": "Hafif soğuk hassasiyetim var",
            "pain_scale": 2,
        },
    )
    client.post(
        "/api/v1/ai/patient/assistant",
        headers=_auth_header(hasta_a_user),
        json={
            "mode": "PRE_VISIT",
            "message": "Yüzümde şiddetli şişlik, ateş ve gece uyandıran zonklama başladı",
            "pain_scale": 9,
        },
    )

    queue_resp = client.get(
        "/api/v1/ai/triage-queue?only_unreviewed=true",
        headers=_auth_header(admin_a),
    )
    assert queue_resp.status_code == 200
    queue = queue_resp.json()
    assert len(queue) >= 2
    assert queue[0]["urgency_score"] >= queue[1]["urgency_score"]
    assert queue[0]["patient_full_name"] is not None

    # Farklı kliniğin doktor kuyruğunda Hasta A görünmemeli (tenant isolation)
    queue_b = client.get(
        "/api/v1/ai/triage-queue?only_unreviewed=true",
        headers=_auth_header(admin_b),
    )
    assert queue_b.status_code == 200
    assert all(item["patient_id"] != hasta_a_prof.id for item in queue_b.json())


def test_phase24_ai_pharmacology_drug_allergy_and_interaction_guard(
    client, test_db, ornek_kullanicilar
):
    """
    7. Phase 24: Hastanın anamnezindeki Penisilin alerjisi, kan sulandırıcı (Warfarin) ve
       gebelik bilgilerine göre reçete ilaç kontrendikasyon ve güvenli alternatif motorunu doğrular.
    """
    admin_a = ornek_kullanicilar["admin_a"]
    admin_b = ornek_kullanicilar["admin_b"]
    hasta_a_prof = ornek_kullanicilar["hasta_a_profili"]

    doc = Doctor(
        clinic_id=hasta_a_prof.clinic_id,
        first_name="Kaan",
        last_name="Demir",
        specialty="Endodonti",
        is_active=True,
    )
    srv = Service(
        clinic_id=hasta_a_prof.clinic_id,
        name="Kanal Tedavisi",
        duration_minutes=45,
        is_active=True,
    )
    test_db.add_all([doc, srv])
    test_db.flush()

    app_row = Appointment(
        clinic_id=hasta_a_prof.clinic_id,
        patient_id=hasta_a_prof.id,
        doctor_id=doc.id,
        service_id=srv.id,
        start_datetime=datetime.now(timezone.utc),
        end_datetime=datetime.now(timezone.utc),
        status=AppointmentStatus.CONFIRMED,
    )
    test_db.add(app_row)
    test_db.flush()

    test_db.add(
        PatientIntake(
            clinic_id=hasta_a_prof.clinic_id,
            patient_id=hasta_a_prof.id,
            appointment_id=app_row.id,
            status=IntakeStatus.COMPLETED,
            allergies="Penisilin ve Amoksisilin Alerjisi",
            medications="Warfarin (Coumadin) kan sulandırıcı",
            medical_history="Mide ülseri öyküsü",
            special_conditions="Gebelik (2. trimester)",
        )
    )
    test_db.commit()

    # A) Tehlikeli reçete kombinasyonu: Augmentin (Penisilin!) + İbuprofen (Ülser + Warfarin + Gebelik!)
    bad_rx = client.post(
        f"/api/v1/ai/patients/{hasta_a_prof.id}/prescription-check",
        headers=_auth_header(admin_a),
        json={"medications": ["Augmentin 1000 mg", "İbuprofen 400 mg"]},
    )
    assert bad_rx.status_code == 200
    bad_data = bad_rx.json()
    assert bad_data["overall_safety_status"] == "CRITICAL_CONTRAINDICATION"
    assert len(bad_data["alerts"]) >= 2
    assert any("Klindamisin" in a["safe_alternative_tr"] for a in bad_data["alerts"])
    assert any("Parasetamol" in a["safe_alternative_tr"] for a in bad_data["alerts"])

    # B) Güvenli alternatif kombinasyonu: Klindamisin 300 mg + Parasetamol 500 mg -> SAFE!
    safe_rx = client.post(
        f"/api/v1/ai/patients/{hasta_a_prof.id}/prescription-check",
        headers=_auth_header(admin_a),
        json={"medications": ["Klindamisin 300 mg", "Parasetamol 500 mg"]},
    )
    assert safe_rx.status_code == 200
    assert safe_rx.json()["overall_safety_status"] == "SAFE"
    assert len(safe_rx.json()["alerts"]) == 0

    # C) Farklı klinik erişememeli (403)
    forbidden = client.post(
        f"/api/v1/ai/patients/{hasta_a_prof.id}/prescription-check",
        headers=_auth_header(admin_b),
        json={"medications": ["Parasetamol 500 mg"]},
    )
    assert forbidden.status_code == 403




