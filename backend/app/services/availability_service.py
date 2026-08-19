"""
Randevu Uygunluk (Availability) Hesaplama Motoru.

Bu modül doktor çalışma saatleri, izin dönemleri, hizmet süresi,
mevcut randevular ve tenant sınırlarını dikkate alarak alınabilir randevu saatlerini üretir.
"""

from datetime import date, datetime, time, timedelta, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.clinic import Clinic
from app.models.doctor import Doctor
from app.models.service import Service
from app.models.schedule import DoctorSchedule, DoctorTimeOff
from app.models.appointment import Appointment, AppointmentStatus
from app.schemas.availability import SlotBilgisi, MusaittikYaniti

# Sabit Zaman Dilimi Adımı (15 dakika)
SLOT_INTERVAL_MINUTES = 15


def uygun_randevu_saatlerini_getir(
    db: Session,
    klinik_id: int,
    doktor_id: int,
    hizmet_id: int,
    hedef_tarih: date,
) -> MusaittikYaniti:
    """
    Belirtilen klinik, doktor, hizmet ve tarih için alınabilir uygun randevu saatlerini hesaplar.
    
    Kontrol Sırası:
    1. Klinik, Doktor ve Hizmet varlığı, aktifliği ve tenant doğrulaması.
    2. Doktorun ilgili hizmeti verip vermediği (DoctorService eşleşmesi).
    3. Haftalık çalışma planı (DoctorSchedule) bloğu içerisinde kalma kontrolü.
    4. İzin dönemleri (DoctorTimeOff) ile çakışmama kontrolü.
    5. İptal edilmemiş mevcut randevular (Appointment) ile çakışmama kontrolü.
    6. Geçmiş saatleri filtreleme.
    """
    # 1. Kliniği doğrula
    klinik = db.query(Clinic).filter(Clinic.id == klinik_id, Clinic.is_active == True).first()
    if not klinik:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Klinik bulunamadı veya pasif durumda.",
        )

    # 2. Doktoru doğrula
    doktor = db.query(Doctor).filter(Doctor.id == doktor_id, Doctor.clinic_id == klinik_id).first()
    if not doktor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doktor bulunamadı veya bu kliniğe ait değil.",
        )
    if not doktor.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Doktor aktif durumda değildir.",
        )

    # 3. Hizmeti doğrula
    hizmet = db.query(Service).filter(Service.id == hizmet_id, Service.clinic_id == klinik_id).first()
    if not hizmet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hizmet bulunamadı veya bu kliniğe ait değil.",
        )
    if not hizmet.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Hizmet aktif durumda değildir.",
        )

    # 4. Doktor - Hizmet eşleşmesini doğrula
    if hizmet not in doktor.services:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seçilen doktor bu hizmeti vermemektedir.",
        )

    hizmet_suresi = timedelta(minutes=hizmet.duration_minutes)
    haftanin_gunu = hedef_tarih.weekday()  # 0 = Pazartesi, 6 = Pazar

    # 5. Doktorun ilgili gündeki aktif çalışma planlarını getir
    calisma_planlari = (
        db.query(DoctorSchedule)
        .filter(
            DoctorSchedule.doctor_id == doktor_id,
            DoctorSchedule.clinic_id == klinik_id,
            DoctorSchedule.day_of_week == haftanin_gunu,
            DoctorSchedule.is_active == True,
        )
        .all()
    )

    if not calisma_planlari:
        return MusaittikYaniti(
            date=hedef_tarih,
            clinic_id=klinik_id,
            doctor_id=doktor_id,
            service_id=hizmet_id,
            duration_minutes=hizmet.duration_minutes,
            slots=[],
        )

    # 6. İlgili günün başlangıç ve bitiş zaman aralıklarını belirle (UTC zaman dilimli)
    gun_baslangici = datetime.combine(hedef_tarih, time.min).replace(tzinfo=timezone.utc)
    gun_bitisi = datetime.combine(hedef_tarih, time.max).replace(tzinfo=timezone.utc)

    # 7. Doktorun izinlerini getir
    izinler = (
        db.query(DoctorTimeOff)
        .filter(
            DoctorTimeOff.doctor_id == doktor_id,
            DoctorTimeOff.clinic_id == klinik_id,
            DoctorTimeOff.start_datetime < gun_bitisi,
            DoctorTimeOff.end_datetime > gun_baslangici,
        )
        .all()
    )

    # 8. Mevcut aktif (iptal edilmemiş) randevuları getir
    mevcut_randevular = (
        db.query(Appointment)
        .filter(
            Appointment.doctor_id == doktor_id,
            Appointment.clinic_id == klinik_id,
            Appointment.status != AppointmentStatus.CANCELLED,
            Appointment.start_datetime < gun_bitisi,
            Appointment.end_datetime > gun_baslangici,
        )
        .all()
    )

    simdiki_zaman = datetime.now(timezone.utc)
    uygun_slotlar: List[SlotBilgisi] = []

    # 9. Her çalışma bloğu için slot üret ve filtrele
    for plan in calisma_planlari:
        blok_baslangic = datetime.combine(hedef_tarih, plan.start_time).replace(tzinfo=timezone.utc)
        blok_bitis = datetime.combine(hedef_tarih, plan.end_time).replace(tzinfo=timezone.utc)

        aday_baslangic = blok_baslangic
        while aday_baslangic + hizmet_suresi <= blok_bitis:
            aday_bitis = aday_baslangic + hizmet_suresi

            # Geçmiş saat kontrolü (günümüz tarihi için)
            if aday_baslangic <= simdiki_zaman:
                aday_baslangic += timedelta(minutes=SLOT_INTERVAL_MINUTES)
                continue

            # İzin kontrolü (Çakışma: aday_baslangic < izin.end AND aday_bitis > izin.start)
            izinde_mi = False
            for izin in izinler:
                # timezone farklarını eşitle
                start_dt = izin.start_datetime.replace(tzinfo=timezone.utc) if izin.start_datetime.tzinfo is None else izin.start_datetime
                end_dt = izin.end_datetime.replace(tzinfo=timezone.utc) if izin.end_datetime.tzinfo is None else izin.end_datetime

                if aday_baslangic < end_dt and aday_bitis > start_dt:
                    izinde_mi = True
                    break

            if izinde_mi:
                aday_baslangic += timedelta(minutes=SLOT_INTERVAL_MINUTES)
                continue

            # Randevu çakışma kontrolü (Çakışma: aday_baslangic < randevu.end AND aday_bitis > randevu.start)
            randevu_cakisiyor = False
            for randevu in mevcut_randevular:
                r_start = randevu.start_datetime.replace(tzinfo=timezone.utc) if randevu.start_datetime.tzinfo is None else randevu.start_datetime
                r_end = randevu.end_datetime.replace(tzinfo=timezone.utc) if randevu.end_datetime.tzinfo is None else randevu.end_datetime

                if aday_baslangic < r_end and aday_bitis > r_start:
                    randevu_cakisiyor = True
                    break

            if randevu_cakisiyor:
                aday_baslangic += timedelta(minutes=SLOT_INTERVAL_MINUTES)
                continue

            # Tüm kontrollerden geçen slot uygun slotlara eklenir
            uygun_slotlar.append(
                SlotBilgisi(start_datetime=aday_baslangic, end_datetime=aday_bitis)
            )

            aday_baslangic += timedelta(minutes=SLOT_INTERVAL_MINUTES)

    return MusaittikYaniti(
        date=hedef_tarih,
        clinic_id=klinik_id,
        doctor_id=doktor_id,
        service_id=hizmet_id,
        duration_minutes=hizmet.duration_minutes,
        slots=uygun_slotlar,
    )
