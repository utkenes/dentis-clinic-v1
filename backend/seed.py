"""
Veritabanı Başlangıç Tohum Verileri (Seed Data Script).

Bu betik Bal Dental varsayılan kliniğini ve örnek ADMIN, STAFF, PATIENT hesaplarını ekler.
"""

import sys
import os

# Backend kök dizinini sys.path'e ekle
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.db.session import SessionLocal
from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.core.security import sifre_hashle


def seed_verilerini_yukle():
    db = SessionLocal()
    try:
        print("Tohum verileri yükleniyor...")

        # 1. Varsayılan Klinik: Bal Dental
        bal_dental = db.query(Clinic).filter(Clinic.slug == "bal-dental").first()
        if not bal_dental:
            bal_dental = Clinic(
                name="Bal Dental Clinic",
                slug="bal-dental",
                logo_url="https://images.unsplash.com/photo-1629909613654-28e377c37b09?w=300",
                primary_color="#0EA5E9",
                phone="+90 212 555 0199",
                email="info@baldental.com",
                address="Atatürk Cad. No:142 Kadıköy, İstanbul",
                is_active=True,
            )
            db.add(bal_dental)
            db.flush()
            print(f"Klinik oluşturuldu: {bal_dental.name} (ID: {bal_dental.id})")
        else:
            print(f"Klinik zaten mevcut: {bal_dental.name}")

        # 2. Admin Hesabı
        admin_user = db.query(User).filter(User.email == "admin@baldental.com").first()
        if not admin_user:
            admin_user = User(
                clinic_id=bal_dental.id,
                email="admin@baldental.com",
                password_hash=sifre_hashle("AdminPass123!"),
                role=UserRole.ADMIN,
                is_active=True,
            )
            db.add(admin_user)
            print("Admin kullanıcısı oluşturuldu: admin@baldental.com")

        # 3. Personel Hesabı
        staff_user = db.query(User).filter(User.email == "staff@baldental.com").first()
        if not staff_user:
            staff_user = User(
                clinic_id=bal_dental.id,
                email="staff@baldental.com",
                password_hash=sifre_hashle("StaffPass123!"),
                role=UserRole.STAFF,
                is_active=True,
            )
            db.add(staff_user)
            print("Personel kullanıcısı oluşturuldu: staff@baldental.com")

        # 4. Örnek Hasta Hesabı ve Profili
        patient_user = db.query(User).filter(User.email == "patient@baldental.com").first()
        if not patient_user:
            patient_user = User(
                clinic_id=bal_dental.id,
                email="patient@baldental.com",
                password_hash=sifre_hashle("PatientPass123!"),
                role=UserRole.PATIENT,
                is_active=True,
            )
            db.add(patient_user)
            db.flush()

            patient_profile = Patient(
                clinic_id=bal_dental.id,
                user_id=patient_user.id,
                first_name="Ahmet",
                last_name="Yılmaz",
                phone="+90 532 111 2233",
                email="patient@baldental.com",
            )
            db.add(patient_profile)
            print("Hasta kullanıcısı ve profili oluşturuldu: patient@baldental.com")

        db.commit()
        print("Tohum verileri başarıyla yüklendi!")
    except Exception as e:
        db.rollback()
        print(f"Tohum verileri yüklenirken hata oluştu: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_verilerini_yukle()
