# 🦷 Dentis Clinic — AI Diş Çürük Tespiti & Profil Duyarlı Klinik Karar Destekli Çok Kiracılı (Multi-Tenant) Dental SaaS Platformu

**Dentis Clinic**, diş klinikleri için uçtan uca geliştirilmiş; **FastAPI (Python)**, **PostgreSQL + SQLAlchemy 2**, **React + TypeScript (Doktor / Klinik Yönetimi / Hasta Portalı)** ve **Flutter (Mobil Hasta Uygulaması)** katmanlarından oluşan çok kiracılı (*multi-tenant*) klinik yönetim ve yapay zekâ destekli teşhis platformudur.

Platform; 19 fazlık kurumsal klinik altyapısının (FDI Odontogram, Tedavi Planlama, Doktor Koltuk Başı Çalışma Alanı, Reçete, Onam, Sterilizasyon, Stok, Laboratuvar, SaaS Abonelik ve Güvenlik Sertleştirmesi) üzerine **Phase 20: Medikal Görüntü İşleme Tabanlı Diş Çürük Tespit Motoru (`CLAHE + Black-Hat + NMS`)** ve **Hasta Profili / Odontogram Hafızalı Muayene Öncesi & Sonrası Klinik Triyaj Asistanı** entegre edilerek tamamlanmıştır.

---

## 1. Monorepo Mimarisi

```text
dentis-clinic-v1/
├── backend/                                      # FastAPI + SQLAlchemy 2 + Alembic + OpenCV AI Motoru
│   ├── alembic/versions/                         # 001..015 aşamalı veritabanı şema göçleri (Migrations)
│   ├── app/
│   │   ├── api/v1/endpoints/ai_clinical.py       # AI Radyoloji & Klinik Triyaj REST API uç noktaları
│   │   ├── services/ai_caries_service.py         # CLAHE + Morfolojik Black-Hat Radyolüsensi & NMS Çürük Motoru
│   │   ├── services/ai_clinical_assistant_service.py # Odontogram & Anamnez Duyarlı Muayene Öncesi/Sonrası Triyaj
│   │   ├── models/                               # Klinik, Odontogram, Randevu, Reçete, Stok, SaaS modelleri
│   │   └── schemas/                              # Pydantic v2 doğrulama şemaları
│   └── tests/                                    # Pytest birim, entegrasyon, güvenlik ve AI radyoloji testleri
├── admin/                                        # React 18 + Vite + TypeScript + TanStack Query Web Platformu
│   └── src/
│       ├── features/clinical-ai/AiRadiologyCariesPanel.tsx # Çok katmanlı X-Ray / Isı Haritası / Odontogram işleyici
│       ├── features/patients/OdontogramChart.tsx # FDI 32 yetişkin + 20 süt dişi interaktif Odontogram şeması
│       ├── pages/doctor/                         # Doktor Chairside (Koltuk Başı) ve Takvim çalışma alanı
│       ├── pages/patient/PatientAiAssistantPage.tsx # Muayene öncesi triyaj & muayene sonrası bakım asistanı
│       └── __tests__/                            # Vitest + React Testing Library arayüz testleri
├── mobile/                                       # Flutter Material 3 White-Label Mobil Hasta Uygulaması
└── docker-compose.yml                            # Yerel PostgreSQL 16 servis yapılandırması
```

---

## 2. Algoritmik Katmanlar (Phase 20 — AI Radyoloji & Klinik Karar Destek)

### 2.1. Medikal Dental Görüntü İşleme & Diş Çürük Tespiti (`ai_caries_service.py`)
Yüklenen **Bitewing / Panoramik Röntgen (X-Ray)** veya **Ağız İçi Fotoğraf** üzerinde 6 aşamalı bilgisayarla görme boru hattı çalışır:

1. **Modalite Sınıflandırması:** HSV renk uzayında ortalama doygunluk ($\bar{S} < 32$) analiziyle radyografi ve renkli ağız içi fotoğraf ayrımı yapılır.
2. **Kenar Koruyucu Gürültü Bastırma (Bilateral Filtering):** Mine-dentin birleşim sınırlarını (*DEJ*) bulanıklaştırmadan röntgen kuantum gürültüsünü temizler.
3. **CLAHE (*Contrast Limited Adaptive Histogram Equalization*):** $8 \times 8$ yerel karolarda `clipLimit=2.6` ile erken dönem mine demineralizasyon kontrastını güçlendirir.
4. **Anatomik Kuron Zarflama:** Otsu eşikleme ve eliptik morfolojik kapama (`MORPH_CLOSE`) ile siyah ağız boşluğu / arka plan maskelenerek yanlış pozitifler engellenir.
5. **Morfolojik Black-Hat Radyolüsensi Çıkarımı:** Sağlam ve parlak mine dokusu içinde lokalize karanlık mineral kaybı (çürük kavitasyon) odakları $B(I) = (I \bullet K) - I$ dönüşümüyle ayrıştırılır; aynı anda `>98.8` persentil radyoopak bölgeler mevcut dolgu/restorasyon (`filling`) olarak işaretlenir.
6. **IoU Non-Maximum Suppression (NMS), Derinlik Derecelendirmesi & Otomatik Odontogram Aktarımı:**
   - Çakışan aday kutular `IoU > 0.28` eşiğiyle elenir, optik yoğunluk düşüşüne ($\Delta I$) göre **`E1-E2` (Başlangıç Mine)**, **`D1` (Orta Dentin)** ve **`D2-D3` (Derin Dentin / Pulpa Riski)** olarak sınıflandırılır.
   - Doktor arayüzde **Ham ↔ CLAHE ↔ Radyolüsensi Isı Haritası (Jet Colormap) ↔ AI Kutular** katmanlarını inceleyip tek tıkla bulguyu hastanın **FDI Odontogram (`ToothFinding`)** kaydına işler.

### 2.2. Hasta Profili & Odontogram Duyarlı Muayene Öncesi / Sonrası Klinik Asistan (`ai_clinical_assistant_service.py`)
Standart metin botlarından farklı olarak hastanın veritabanındaki **canlı klinik bağlamını** (`ToothFinding` aktif çürükleri, `ClinicalProcedure` son yapılan işlemleri, `Prescription` aktif ilaçları ve `PatientIntake` alerji/kronik hastalık kayıtları) okuyan çift modlu karar motorudur:

- **Muayene Öncesi (`PRE_VISIT`) Triyaj Modu:** Semptom ağırlıkları, VAS ağrı şiddeti (`0–10`), kayıtlı Odontogram çürükleri ve varsa **AI Röntgen Ön-Tarama** çıktısını birleştirerek `0–100` arası **Aciliyet Skoru** (`ROUTINE`, `PRIORITY_48H`, `URGENT_SAME_DAY`, `EMERGENCY_IMMEDIATE`), olasılıklı ön tanılar ve hedef uzmanlık branşı (*Endodonti, Cerrahi, Restoratif, Periodontoloji*) üretir.
- **Muayene Sonrası (`POST_VISIT`) Bakım & Komplikasyon Modu:** Hastaya uygulanan son işleme (*Cerrahi Çekim, Kanal Tedavisi, Kompozit Dolgu*) ve reçetesine özel bakım adımlarını sunar; durmayan kanama, sekonder enfeksiyon/ateş, alveolit (*dry socket*) veya dolgu oklüzal yüksekliği gibi komplikasyonlarda kırmızı bayrak uyarısı üretir.

### 2.3. Kapalı Döngü Klinik Öncelikli Otomatik Tedavi Planlayıcı & Kalıcı Triyaj Hafızası (`Phase 21`)
- **Klinik Aciliyet Sıralı Tedavi Planı Sentezleyici (`ai_treatment_planner_service.py`):** Çoklu AI çürük/lezyon bulgularını $P(d) = w_{\text{şiddet}} + 12\cdot\text{güven} + w_{\text{molar}}$ öncelik puanına göre **Faz I (Endodonti / Enfeksiyon Kontrolü) → Faz II (Restoratif Dolgu) → Faz III (Koruyucu Florür/Fissür)** sırasına dizerek tek tıkla hem eksik Odontogram bulgularını senkronize eder hem de maliyet tahminli `TreatmentPlan` oluşturur.
- **Hekim Triyaj Bildirim Kuyruğu & Flutter Mobil Asistan (`016_phase21_ai_triage_logs`, `ai_assistant_screen.dart`):** Hastanın web portalından veya **Flutter mobil uygulamasından** yaptığı muayene öncesi/sonrası triyaj oturumları `ai_triage_logs` tablosuna kaydedilir ve hekimin hasta ekranında aciliyet rozetiyle canlı görüntülenir.

---

## 3. Hızlı Başlangıç (Yerel Geliştirme ve Testler)

### 1. Veritabanı ve Backend (FastAPI)
```bash
docker compose up -d db

cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python seed.py
uvicorn app.main:app --reload --port 8000
```
- Swagger API Dokümantasyonu: `http://localhost:8000/docs`
- Backend Test Paketi: `pytest tests/test_phase20_ai_clinical.py -v`

### 2. Web Platformu (Admin / Doktor / Hasta Portalı)
```bash
cd admin
npm install
npm run dev
```
- Web Arayüzü: `http://localhost:5173`
- Frontend Test Paketi: `npx vitest run`

### 3. Varsayılan Demo Hesapları (`Bal Dental`)
- **Klinik Yönetici:** `admin@baldental.com` / `AdminPass123!`
- **Klinik Personeli:** `staff@baldental.com` / `StaffPass123!`
- **Örnek Hasta:** `patient@baldental.com` / `PatientPass123!`
