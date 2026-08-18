# White-Label Dental Clinic Mobile & Web Platform

A production-minded, multi-tenant dental clinic appointment platform powered by FastAPI, PostgreSQL, Flutter, and React.

## Monorepo Architecture

```text
dental-platform/
├── backend/            # FastAPI + SQLAlchemy 2 + Alembic API backend
├── mobile/             # Flutter patient app with Material 3 & dynamic white-label branding
├── admin/              # React + Vite + TypeScript staff & clinic admin web panel
├── docs/               # System & architecture documentation
├── docker-compose.yml  # Local PostgreSQL 16 service configuration
├── README.md           # Setup and developer workflow instructions
└── .env.example        # Environment variables template
```

## Quick Start (Local Development)

### 1. Database Setup
Start the local PostgreSQL 16 container:
```bash
docker compose up -d db
```

### 2. Backend Setup
Navigate to the `backend/` directory, create a virtual environment, install dependencies, run migrations, and execute the seed script:

```bash
cd backend
python -m venv venv
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
alembic upgrade head
python seed.py
uvicorn app.main:app --reload --port 8000
```
API Documentation will be available at: [http://localhost:8000/docs](http://localhost:8000/docs)

### 3. Patient Mobile App Setup
Navigate to the `mobile/` directory and start the Flutter app:

```bash
cd mobile
flutter pub get
flutter run -d chrome
```

### 4. Admin Web Panel Setup
Navigate to the `admin/` directory and start the Vite development server:

```bash
cd admin
npm install
npm run dev
```
Admin Dashboard will be available at: [http://localhost:5173](http://localhost:5173)

---

## Default Seed Credentials

- **Default Clinic**: Bal Dental (`slug: bal-dental`)
- **Admin Account**: `admin@baldental.com` / `AdminPass123!`
- **Staff Account**: `staff@baldental.com` / `StaffPass123!`
- **Demo Patient**: `patient@baldental.com` / `PatientPass123!`
