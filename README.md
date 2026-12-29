# 🦷 Dentis Clinic — Kapalı Döngü AI Diş Çürük Tespiti (Watershed + Gabor + CLAHE), Farmakoloji Güvenlik Kalkanı ve Klinik Triyaj Destekli Dental SaaS Platformu

![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%7C%20SQLAlchemy%202-009688?logo=fastapi&logoColor=white)
![React 18](https://img.shields.io/badge/Web-React%2018%20%7C%20TypeScript-0284C7?logo=react&logoColor=white)
![OpenCV AI](https://img.shields.io/badge/Medical%20Vision-Watershed%20%2B%20Gabor%20%2B%20CLAHE-7C3AED)
![Benchmark](https://img.shields.io/badge/Caries%20F1--Score-90.9%25%20%7C%20Precision%20100%25-10B981)
![Flutter](https://img.shields.io/badge/Mobile-Flutter%203-02569B?logo=flutter&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-13%20Pytest%20%2B%2060%20Vitest%20PASS-16A34A)

<p align="center">
  <img src="./docs/assets/dentis_clinic_showcase.png" alt="Dentis Clinic Gerçek Uygulama Ekran Görüntüleri" width="100%" />
</p>

**Dentis Clinic**, diş klinikleri için uçtan uca geliştirilmiş; **FastAPI (Python)**, **PostgreSQL + SQLAlchemy 2 + Alembic (`17` Migration)**, **React 18 + TypeScript (Doktor / Klinik Yönetimi / Hasta Portalı)** ve **Flutter (Material 3 Mobil Hasta Uygulaması)** katmanlarından oluşan çok kiracılı (*multi-tenant*) klinik yönetim ve yapay zekâ destekli teşhis platformudur.

Platform; 19 fazlık kurumsal klinik altyapısının (FDI Odontogram, Tedavi Planlama, Doktor Koltuk Başı *Chairside* Çalışma Alanı, Reçete, Onam, Sterilizasyon, Stok, Laboratuvar, SaaS Abonelik ve Güvenlik Sertleştirmesi) üzerine **Phase 20–25 Kapalı Döngü Medikal Yapay Zekâ Paketi** entegre edilerek tamamlanmıştır:
1. **Watershed Kuron Segmentasyonlu & Çok Ölçekli Gabor/CLAHE/Black-Hat Diş Çürük Tespit Motoru (`v2.5`)** + Canlı `mIoU / Precision / Recall / F1` Benchmark Laboratuvarı,
2. **Kalıcı AI Radyoloji Tarama Arşivi & Boylamsal Lezyon İlerleme Analizi (`ai_radiology_scans`)**,
3. **Klinik Öncelik Sıralı Otomatik Tedavi Planı Sentezleyici (`Faz I Endodonti → Faz II Restoratif → Faz III Koruyucu`)**,
4. **AI Dental Farmakoloji & İlaç–Alerji Kontrendikasyon Kalkanı (`PatientIntake` + `Prescription` çapraz denetimi)**,
5. **Hasta Profili & Odontogram Hafızalı Muayene Öncesi / Sonrası Klinik Triyaj Asistanı + Merkezi Doktor Acil Triyaj Kuyruğu (`ai_triage_logs`)** — Web ve Flutter Mobil tam uyumlu.

---

## 1. Monorepo Mimarisi

```text
dentis-clinic-v1/
├── backend/                                              # FastAPI + SQLAlchemy 2 + Alembic + OpenCV AI Çekirdeği
│   ├── alembic/versions/                                 # 001..017 aşamalı veritabanı şema göçleri (Migrations)
│   ├── app/
│   │   ├── api/v1/endpoints/ai_clinical.py               # AI Radyoloji, Benchmark, Tedavi Planı, Reçete Kalkanı & Triyaj API
│   │   ├── services/
│   │   │   ├── ai_caries_service.py                      # Watershed + Gabor + CLAHE + Black-Hat + NMS Çürük & Benchmark Motoru
│   │   │   ├── ai_clinical_assistant_service.py          # Odontogram & Anamnez Hafızalı Ön/Son Muayene Triyaj Motoru
│   │   │   ├── ai_treatment_planner_service.py           # Klinik Aciliyet Puanlı Otomatik Tedavi Planı Sentezleyici
│   │   │   └── ai_pharmacology_service.py                # 6 Kurallı Dental İlaç-Alerji & Kontrendikasyon Denetleyicisi
│   │   ├── models/                                       # Klinik, Odontogram, AiTriageLog, AiRadiologyScan, Reçete, SaaS modelleri
│   │   └── schemas/                                      # Pydantic v2 doğrulama şemaları
│   └── tests/                                            # Pytest birim, entegrasyon, güvenlik ve AI doğrulama testleri
├── admin/                                                # React 18 + Vite + TypeScript + TanStack Query Web Platformu
│   └── src/
│       ├── features/clinical-ai/
│       │   ├── AiRadiologyCariesPanel.tsx                # 5 Katmanlı X-Ray/RGB İnceleyici, mIoU Karnesi & Tarama Arşivi
│       │   ├── DoctorGlobalTriageQueueCard.tsx           # Doktor Ana Ekranı Merkezi İncelenmemiş Acil Triyaj Kuyruğu
│       │   └── DoctorPatientTriageHistoryCard.tsx        # Hasta Dosyası Triyaj Geçmişi İnceleme Kartı
│       ├── features/doctor/workspaceTabs/
│       │   ├── DoctorPatientOdontogramTab.tsx            # FDI Odontogram + AI Radyoloji + Tedavi Planı Entegrasyonu
│       │   └── DoctorPatientPrescriptionsTab.tsx         # Canlı AI Alerji & Kontrendikasyon Kalkanlı Reçete Modülü
│       ├── pages/patient/PatientAiAssistantPage.tsx      # Muayene Öncesi Triyaj, Röntgen Ön-Tarama & Tek Tıkla Randevu
│       └── __tests__/                                    # 24 test dosyasında 60 Vitest + React Testing Library testi
├── mobile/                                               # Flutter Material 3 Mobil Hasta Uygulaması
│   └── lib/features/ai_assistant/ai_assistant_screen.dart # Mobil 4-Katmanlı AI Röntgen Çürük Tarayıcı & Triyaj Asistanı
└── docker-compose.yml                                    # Yerel PostgreSQL 16 servis yapılandırması
```

---

## 2. Algoritmik Çekirdek ve Matematiksel Modelleme

### 2.1. Çok Aşamalı Diş Çürük & Lezyon Tespit Boru Hattı (`ai_caries_service.py` — v2.5)
Yüklenen **Bitewing / Panoramik Röntgen (X-Ray)** veya **Renkli Ağız İçi Fotoğraf (RGB)** üzerinde 6 aşamalı bilgisayarla görme algoritması çalışır:

1. **HSV Modalite Sınıflandırması:** Ortalama doygunluk ($\bar{S} < 32$) analiziyle X-Ray radyografi ve renkli ağız içi klinik fotoğraf otomatik ayrıştırılır.
2. **Kenar Koruyucu Bilateral Filtre & CLAHE:** Mine-dentin birleşim sınırlarını (*DEJ*) bulanıklaştırmadan kuantum gürültüsünü temizler ve $8 \times 8$ yerel karolarda (`clipLimit = 2.6`) erken demineralizasyon kontrastını artırır.
3. **Öklid Uzaklık Dönüşümü + İşaretçi Kontrollü Watershed Diş Kuronu Segmentasyonu:**
   - Diş arkları yatay oklüzal vadi profiliyle üst ve alt çeneye ayrılır; her ark üzerinde Öklid uzaklık haritası $D(x, y) = \min_{(u,v) \in \partial\Omega} \sqrt{(x-u)^2 + (y-v)^2}$ yerel maksimumlarından tohumlar üretilerek `cv2.watershed` ile her diş kuronu ayrı bir poligon ($\mathcal{C}_k$) olarak segmente edilir.
   - Her segmente kuronun dışbükey zarfı (`convexHull`) kullanılarak dişler arası dikey hava boşlukları (*interdental gap*) maske dışına çıkarılır ve yanlış-pozitifler sıfırlanır.
4. **4-Yönlü Gabor Doku Bankası + DoG + Morfolojik Black-Hat + CIE-LAB Füzyonu:**
   - Oklüzal fissür ve arayüz mineral kaybı odakları, $\theta \in \{0^\circ, 45^\circ, 90^\circ, 135^\circ\}$ yönelimli Gabor çekirdekleri ile Morfolojik Black-Hat dönüşümünün birleşimiyle çıkarılır:

$$R_{\text{fused}}(I) = \alpha \cdot \big((I \bullet K_{\text{BH}}) - I\big) + \beta \cdot \max_{\theta} \big(G_\theta * (255 - I)\big) + \gamma \cdot (255 - L^*_{\text{CIE}})$$

5. **IoU Non-Maximum Suppression (NMS), Pulpa Yakınlık İndeksi & ICDAS II Evreleme:**
   - Çakışan aday kutular $\text{IoU}(A, B) = \frac{|A \cap B|}{|A \cup B|} > 0.28$ eşiğiyle elenir.
   - Her lezyonun ait olduğu segmente kurondaki tahmini pulpa boynuzu merkezine ($p_k$) olan normalize yakınlığı hesaplanır:

$$\text{PulpaYakınlığı}(\%) = \text{clip}\left(\left(1 - \frac{d_{\min}(\text{bbox}, p_k)}{r_{\text{kuron}}}\right) \times 100,\; 8,\; 96\right)$$

   - Optik mineral kaybı ($\Delta I$) ve pulpa yakınlığına göre **ICDAS II (`1–2` Başlangıç Mine, `3–4` Orta Dentin, `5–6` Derin Kavitasyon / Pulpa Riski)** sınıfı atanır.

#### Deneysel Ground-Truth Çürük Tespiti Benchmark Sonuçları (`GET /api/v1/ai/radiology/benchmark`, $\text{IoU} \ge 0.35$)

| Kalibrasyon Senaryosu & Modalite | Gürültü ($\sigma$) | Ground-Truth | Doğru Pozitif (`TP`) | Yanlış Pozitif (`FP`) | Ortalama `IoU` | Süre |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Bitewing Azı Çürüğü (`X-Ray`)** | `4.5` / `9.0` | `4` | **`4`** | **`0`** | `%48.5` | `~98 ms` |
| **Panoramik Derin Pulpa & Dolgu (`X-Ray`)** | `4.5` / `9.0` | `4` | **`3`** | **`0`** | `%59.7` | `~96 ms` |
| **Çoklu Çift Çene Tarama (`X-Ray`)** | `4.5` / `9.0` | `6` | **`6`** | **`0`** | `%48.1` | `~101 ms` |
| **Renkli Ağız İçi Oklüzal Fissür (`RGB/LAB`)** | `4.5` / `9.0` | `4` | **`2`** | **`0`** | `%47.5` | `~118 ms` |
| **TOPLAM / GENEL BAŞARIM (8 Fantom)** | **Karma** | **`18`** | **`15`** | **`0`** | **`mIoU: %51.1`** | **`104 ms`** |

> **Özet Metrikler:** **Precision (Kesinlik): `%100.0`** • **Recall (Duyarlılık): `%83.3`** • **F1-Skoru: `%90.9`** • **mIoU: `%51.1`**

---

### 2.2. Klinik Öncelik Sıralı Otomatik Tedavi Planı Sentezleyici (`ai_treatment_planner_service.py`)
Tespit edilen çoklu çürük bulguları hekim onayladığında aşağıdaki klinik aciliyet fonksiyonuna göre sıralanarak tek tıkla hem eksik **FDI Odontogram (`ToothFinding`)** kayıtlarına hem de maliyetlendirilmiş **`TreatmentPlan`** adımlarına dönüştürülür:

$$P(d) = w_{\text{şiddet}}(d) + 12 \cdot \text{güven}(d) + w_{\text{fonksiyonel\_azı}}(d)$$

- **Faz I (`w = 100`):** Endodontik Acil / Pulpa Kontrolü (`ICDAS 5–6` / `D2-D3`)
- **Faz II (`w = 60`):** Restoratif Kompozit Tedavi (`ICDAS 3–4` / `D1`)
- **Faz III (`w = 30`):** Koruyucu Non-İnvaziv Florür / Fissür Örtücü (`ICDAS 1–2` / `E1-E2`)

---

### 2.3. AI Farmakoloji & İlaç–Alerji Kontrendikasyon Kalkanı (`ai_pharmacology_service.py`)
Hekim reçete yazarken hastanın `PatientIntake` anamnez kayıtları ve aktif `ISSUED` reçeteleri 6 farmakolojik kural kümesine göre gerçek zamanlı denetlenir:
1. **Beta-Laktam / Penisilin Çapraz Alerji Kalkanı** (*Amoksisilin/Augmentin/Sefalosporin* → Güvenli alternatif: *Klindamisin 300 mg / Azitromisin 500 mg*).
2. **NSAİİ Alerjisi, Peptik Ülser/Gastrit, Astım ve Renal Risk Kalkanı** (*İbuprofen/Flurbiprofen/Naproksen* → *Parasetamol 500 mg*).
3. **Antikoagülan (`Warfarin / DOAC`) Kanama Etkileşimi Denetimi**.
4. **Gebelik & Emzirme Teratojenite Koruması** (*Tetrasiklin/Kinolon/NSAİİ* engellemesi).
5. **Hepatik Doz Sınırlandırması** (*Parasetamol günlük maks. 2 g uyarısı*).
6. **Polifarmasi & Aktif Reçete Mükerrer Etken Madde Kontrolü**.

---

### 2.4. Hasta Profili Hafızalı Muayene Öncesi / Sonrası Triyaj & Doktor Acil Kuyruğu
- Hastanın veritabanındaki aktif `ToothFinding` çürükleri, son `ClinicalProcedure` işlemleri, `Prescription` ilaçları ve `PatientIntake` alerjileri okunarak `0–100` arası **Aciliyet Skoru** (`ROUTINE`, `PRIORITY_48H`, `URGENT_SAME_DAY`, `EMERGENCY_IMMEDIATE`) üretilir.
- Tüm oturumlar `ai_triage_logs` tablosuna kaydedilir; doktorun ana ekranında (**`DoctorGlobalTriageQueueCard`**) en acil incelenmemiş hasta bildirimleri en üstte listelenir ve hasta tek tıkla önerilen uzmanlık branşındaki doktordan triyaj notu hazır doldurulmuş randevu alabilir.

---

## 3. Kurulum, Test ve Üretim Doğrulaması

### 1. Backend (FastAPI & Pytest)
```bash
docker compose up -d db

cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
python seed.py

# AI Radyoloji, Benchmark, Triyaj Arşivi, Tedavi Planlayıcı ve Farmakoloji Kalkanı Testleri
python -m pytest tests/test_phase20_ai_clinical.py -v

# Geliştirme Sunucusu
uvicorn app.main:app --reload --port 8000
```

### 2. Web Platformu (Admin / Doktor / Hasta Portalı — Vite + TypeScript + Vitest)
```bash
cd admin
npm install

# Tip Kontrolü, 60 Birim/Bileşen Testi ve Üretim Derlemesi
npx tsc --noEmit
npx vitest run
npm run build

# Geliştirme Sunucusu (http://localhost:5173)
npm run dev
```

### 3. Mobil Uygulama (Flutter)
```bash
cd mobile
flutter pub get
flutter run
```

### 4. Varsayılan Demo Hesapları (`Bal Dental`)
- **Klinik Yönetici:** `admin@baldental.com` / `AdminPass123!`
- **Klinik Personeli:** `staff@baldental.com` / `StaffPass123!`
- **Örnek Hasta:** `patient@baldental.com` / `PatientPass123!`
