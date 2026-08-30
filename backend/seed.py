"""
Veritabanı Başlangıç Tohum Verileri (Seed Data Script).

Bu betik Bal Dental varsayılan kliniğini, Örnek ADMIN, STAFF, PATIENT hesaplarını,
Doktorları, Hizmetleri ve Çalışma Saatlerini otomatik yükler.
"""

import sys
import os
from datetime import time

# Backend kök dizinini sys.path'e ekle
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app.db.session import engine, SessionLocal
from app.db.base import Base
from app.models.clinic import Clinic
from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.schedule import DoctorSchedule
from app.core.security import sifre_hashle


def seed_verilerini_yukle():
    # Tabloları oluştur
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        print("Tohum verileri yükleniyor...")

        # 1. Varsayılan Klinik: Bal Dental
        bal_dental = db.query(Clinic).filter(Clinic.slug == "bal-dental").first()
        if not bal_dental:
            bal_dental = Clinic(
                name="Bal Dental Clinic",
                slug="bal-dental",
                registration_code="DENTIS-BALD-2026",
                logo_url="https://images.unsplash.com/photo-1629909613654-28e377c37b09?w=300",
                primary_color="#0EA5E9",
                phone="+90 212 555 0199",
                email="info@baldental.com",
                address="Atatürk Cad. No:142 Kadıköy, İstanbul",
                is_active=True,
            )
            db.add(bal_dental)
            db.flush()
            print(f"Klinik oluşturuldu: {bal_dental.name} (ID: {bal_dental.id}, Kod: {bal_dental.registration_code})")
        else:
            if not bal_dental.registration_code:
                bal_dental.registration_code = "DENTIS-BALD-2026"
                db.flush()
            print(f"Klinik zaten mevcut: {bal_dental.name} (Kod: {bal_dental.registration_code})")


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
            print("Admin kullanıcısı oluşturuldu: admin@baldental.com (Şifre: AdminPass123!)")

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
            print("Personel kullanıcısı oluşturuldu: staff@baldental.com (Şifre: StaffPass123!)")

        # 4. Örnek Doktor Hesabı ve Profili
        doctor_user = db.query(User).filter(User.email == "doctor@baldental.com").first()
        if not doctor_user:
            doctor_user = User(
                clinic_id=bal_dental.id,
                email="doctor@baldental.com",
                password_hash=sifre_hashle("DoctorPass123!"),
                role=UserRole.DOCTOR,
                is_active=True,
            )
            db.add(doctor_user)
            db.flush()
            print("Doktor kullanıcısı oluşturuldu: doctor@baldental.com (Şifre: DoctorPass123!)")

        # 5. Örnek Hasta Hesabı ve Profili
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
            print("Hasta kullanıcısı ve profili oluşturuldu: patient@baldental.com (Şifre: PatientPass123!)")

        # 6. Örnek Hizmetler
        hizmet1 = db.query(Service).filter(Service.name == "Diş Muayenesi & Teşhis", Service.clinic_id == bal_dental.id).first()
        if not hizmet1:
            hizmet1 = Service(
                clinic_id=bal_dental.id,
                name="Diş Muayenesi & Teşhis",
                description="Detaylı diş ve diş eti muayenesi.",
                duration_minutes=30,
                is_active=True,
            )
            db.add(hizmet1)

        hizmet2 = db.query(Service).filter(Service.name == "Diş Temizliği & Polisaj", Service.clinic_id == bal_dental.id).first()
        if not hizmet2:
            hizmet2 = Service(
                clinic_id=bal_dental.id,
                name="Diş Temizliği & Polisaj",
                description="Detertraj ve diş taşı temizliği.",
                duration_minutes=30,
                is_active=True,
            )
            db.add(hizmet2)
        db.flush()

        # 7. Örnek Doktorlar
        doktor1 = db.query(Doctor).filter(Doctor.first_name == "Selin", Doctor.last_name == "Demir", Doctor.clinic_id == bal_dental.id).first()
        if not doktor1:
            doktor1 = Doctor(
                clinic_id=bal_dental.id,
                user_id=doctor_user.id,
                first_name="Selin",
                last_name="Demir",
                specialty="Pedodonti & Genel Diş Hekimi",
                bio="10 yıllık klinik tecrübeye sahip diş hekimi.",
                is_active=True,
            )
            db.add(doktor1)
            db.flush()
        else:
            if doktor1.user_id is None and doctor_user:
                doktor1.user_id = doctor_user.id
                db.flush()

        # İdempotent Hizmet Eşleştirmesi
        for h in [hizmet1, hizmet2]:
            if h and h not in doktor1.services:
                doktor1.services.append(h)

        # İdempotent Doktor 1 Çalışma Saatleri (Pazartesi-Cuma 09:00-17:00)
        for gun in range(5):
            mevcut_sch = (
                db.query(DoctorSchedule)
                .filter(
                    DoctorSchedule.clinic_id == bal_dental.id,
                    DoctorSchedule.doctor_id == doktor1.id,
                    DoctorSchedule.day_of_week == gun,
                )
                .first()
            )
            if not mevcut_sch:
                sch = DoctorSchedule(
                    clinic_id=bal_dental.id,
                    doctor_id=doktor1.id,
                    day_of_week=gun,
                    start_time=time(9, 0),
                    end_time=time(17, 0),
                    is_active=True,
                )
                db.add(sch)
        print("Örnek doktor, hizmetler ve çalışma saatleri kontrol edildi: Dr. Selin Demir")

        db.commit()

        # Zengin demo veri setini yükle
        from seed_demo_data import seed_rich_demo_data
        seed_rich_demo_data(db)

        print("Tohum verileri başarıyla yüklendi!")
    except Exception as e:
        db.rollback()
        print(f"Tohum verileri yüklenirken hata oluştu: {e}")
    finally:
        db.close()



if __name__ == "__main__":
    seed_verilerini_yukle()
