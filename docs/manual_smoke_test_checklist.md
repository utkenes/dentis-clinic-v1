# Dentis Clinic — Manual Smoke-Test Checklist (Phase 10)

This checklist provides a concise, step-by-step manual test guide for real-device and cross-browser acceptance testing of the Dentis Clinic platform.

---

## 1. Authentication & Session Management

- [ ] **Valid Login (Admin)**
  - Navigate to `/login`.
  - Enter valid Admin credentials (`admin@baldental.com` / password).
  - Verify redirect to `/dashboard`.
  - Verify user info email and `ADMIN` badge display in header.

- [ ] **Valid Login (Staff)**
  - Log in with Staff credentials.
  - Verify redirect to `/dashboard`.
  - Verify `STAFF` badge in header.
  - Verify `Audit Logs` nav item is hidden from sidebar.

- [ ] **Patient Account Login Rejection**
  - Attempt login with a Patient account email.
  - Verify login is rejected with error: *"Hasta hesaplarının yönetim paneline erişim yetkisi yoktur."*

- [ ] **Invalid Credentials**
  - Enter wrong password.
  - Verify error message displays clearly.

- [ ] **Session Persistence & Logout**
  - Refresh page while logged in -> Verify session survives and user remains logged in.
  - Click "Çıkış Yap" (Logout) -> Verify token is cleared and user is redirected to `/login`.
  - Access protected route `/appointments` directly when logged out -> Verify automatic redirect to `/login`.

---

## 2. Patients & Communication Preferences

- [ ] **Patient List Inspection**
  - Open `/patients`.
  - Verify list of clinic patients renders with name, phone, email, appointment count, and registration date.

- [ ] **Patient Communication Preferences Modal**
  - Click "İletişim Tercihleri" for a patient.
  - Verify modal opens with current status for:
    - E-Posta (EMAIL)
    - Kısa Mesaj (SMS)
    - Uygulama İçi (IN_APP)
    - Randevu Hatırlatmaları
  - Toggle a channel switch and click "Tercihleri Kaydet".
  - Verify success message: *"Hasta iletişim tercihleri başarıyla güncellendi."*
  - Re-open modal -> Verify updated toggle states persist.

---

## 3. Appointment Lifecycle Management

- [ ] **Appointment List & Filtering**
  - Open `/appointments`.
  - Filter by date, doctor, or status (`PENDING`, `CONFIRMED`, `COMPLETED`, `CANCELLED`, `NO_SHOW`).
  - Click "Detay" on an appointment -> Verify full detail modal opens.

- [ ] **Valid State Transitions**
  - For `PENDING` appointment:
    - Click "Onayla" -> Status updates to `CONFIRMED`.
  - For `CONFIRMED` appointment:
    - Click "Tamamla" -> Status updates to `COMPLETED`.
    - Click "Gelinmedi" -> Status updates to `NO_SHOW`.
    - Click "İptal" -> Status updates to `CANCELLED`.

- [ ] **Invalid Transition Feedback**
  - Attempt an invalid transition -> Verify server-side rejection message displays in a red alert banner and UI state is preserved.

---

## 4. Notifications & Operations

- [ ] **Admin Notifications History**
  - Open `/notifications`.
  - Filter by channel (`EMAIL`, `SMS`, `IN_APP`) and status (`SENT`, `FAILED`, `PENDING`, `RETRYING`).
  - Verify recipient data is masked (e.g. `a***t@example.com`).

- [ ] **Failed Notification Retry (Admin Only)**
  - Log in as Admin.
  - Locate a `FAILED` notification -> Click "Yeniden Dene".
  - Verify success feedback message and status update to `RETRYING`/`SENT`.
  - Verify `SENT` notifications have no retry button.
  - Log in as Staff -> Verify retry buttons are hidden for non-Admin users.

---

## 5. Doctors, Services & Clinic Management

- [ ] **Doctor Cadre & Schedules**
  - Open `/doctors`.
  - Click "Detay & Saatler" -> Inspect tabs: Profil Bilgisi, Sunulan Hizmetler, Çalışma Saatleri, İzin Dönemleri.
  - As Admin: Test adding a doctor, adding/deleting work hours, and setting time-off.
  - As Staff: Verify write buttons are hidden or disabled (read-only mode).

- [ ] **Services & Clinic Settings**
  - Open `/services` and `/clinic`.
  - Verify active treatments and clinic profile details.
  - As Admin: Test updating clinic name/phone/color and service active status.

---

## 6. Responsive & Mobile Device Validation

- [ ] **Mobile Drawer Navigation (~360 px / ~390 px)**
  - Open app on phone viewport (~360px or ~390px).
  - Verify sidebar collapses automatically into a mobile drawer.
  - Click hamburger menu button in Header -> Verify drawer slides in over backdrop.
  - Click any navigation link or backdrop -> Verify drawer closes smoothly.

- [ ] **Mobile Forms, Tables & Modals**
  - Verify tables scroll horizontally (`overflow-x-auto`) without breaking page width.
  - Verify modals fit small screens with inner scrolling.
  - Verify tap targets and buttons remain easily clickable.
