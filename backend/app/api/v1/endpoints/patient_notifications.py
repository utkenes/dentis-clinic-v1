"""
Hasta Bildirimleri, İletişim Tercihleri, Profil, Doktorlar, Hizmetler ve Uygunluk API Uç Noktaları.
"""

from datetime import date
from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_hasta_getir
from app.services.appointment_service import hasta_profilini_getir
from app.models.user import User
from app.models.notification import Notification
from app.models.doctor import Doctor
from app.models.service import Service
from app.schemas.notification import NotificationResponse, mask_recipient_value
from app.schemas.patient_preference import PatientPreferenceResponse, PatientPreferenceUpdate
from app.schemas.patient import PatientResponse, PatientUpdate
from app.schemas.doctor import DoktorCevabi
from app.schemas.service import HizmetCevabi
from app.schemas.availability import MusaittikYaniti
from app.services import patient_preference_service, clinic_service, availability_service
from app.core.rate_limiter import check_rate_limit

router = APIRouter()


@router.get("/patients/me", response_model=PatientResponse)
def hasta_kendi_profilini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Oturum açmış hastanın kendi profil bilgilerini getirir.
    """
    return hasta_profilini_getir(db, kullanici=mevcut_kullanici)


@router.patch("/patients/me", response_model=PatientResponse)
def hasta_kendi_profilini_guncelle(
    profil_veri: PatientUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Oturum açmış hastanın ad, soyad ve telefon bilgilerini güvenli bir şekilde günceller.
    """
    hasta = hasta_profilini_getir(db, kullanici=mevcut_kullanici)

    if profil_veri.first_name is not None:
        hasta.first_name = profil_veri.first_name.strip()
    if profil_veri.last_name is not None:
        hasta.last_name = profil_veri.last_name.strip()
    if profil_veri.phone is not None:
        hasta.phone = profil_veri.phone.strip()

    db.commit()
    db.refresh(hasta)
    return hasta


@router.get("/patients/me/doctors", response_model=List[DoktorCevabi])
def hasta_kendi_klinik_doktorlarini_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Oturum açmış hastanın kendi kliniğindeki aktif doktorları listeler.
    Klinik kimliği doğrudan oturum açmış kullanıcıdan türetilir.
    """
    hasta = hasta_profilini_getir(db, kullanici=mevcut_kullanici)
    return clinic_service.doktorlari_getir(db, klinik_id=hasta.clinic_id, sadece_aktif=True)


@router.get("/patients/me/services", response_model=List[HizmetCevabi])
def hasta_kendi_klinik_hizmetlerini_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Oturum açmış hastanın kendi kliniğindeki aktif hizmetleri listeler.
    Klinik kimliği doğrudan oturum açmış kullanıcıdan türetilir.
    """
    hasta = hasta_profilini_getir(db, kullanici=mevcut_kullanici)
    return clinic_service.hizmetleri_getir(db, klinik_id=hasta.clinic_id, sadece_aktif=True)


@router.get("/patients/me/doctors/{doctor_id}/services", response_model=List[HizmetCevabi])
def hasta_doktor_hizmetlerini_listele(
    doctor_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Belirli bir doktorun sunduğu aktif hizmetleri listeler.
    Doktorun hastanın kliniğine ait olup olmadığı doğrulanır.
    """
    hasta = hasta_profilini_getir(db, kullanici=mevcut_kullanici)
    return clinic_service.doktor_hizmetlerini_getir(
        db, klinik_id=hasta.clinic_id, doktor_id=doctor_id, sadece_aktif=True
    )



@router.get("/patients/me/availability", response_model=MusaittikYaniti)
def hasta_kendi_klinik_randevu_musaitligini_getir(
    doctor_id: int = Query(..., description="Seçilen doktor ID'si"),
    service_id: int = Query(..., description="Seçilen hizmet ID'si"),
    target_date: date = Query(..., alias="date", description="Randevu tarihi (YYYY-AA-GG)"),
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Oturum açmış hastanın kendi kliniği için randevu uygunluk saatlerini hesaplar.
    İstemciden clinic_id parametresi alınmaz; oturum açmış hastadan türetilir.
    İstenen doktor ve hizmetin hastanın kliniğine ait olup olmadığı doğrulanır.
    """
    hasta = hasta_profilini_getir(db, kullanici=mevcut_kullanici)

    # 1. Doktorun hastanın kliniğine ait ve aktif olduğunu doğrula
    doktor = (
        db.query(Doctor)
        .filter(Doctor.id == doctor_id, Doctor.clinic_id == hasta.clinic_id, Doctor.is_active == True)
        .first()
    )
    if not doktor:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seçilen doktor kliniğinizde bulunmamaktadır veya pasif durumdadır.",
        )

    # 2. Hizmetin hastanın kliniğine ait ve aktif olduğunu doğrula
    hizmet = (
        db.query(Service)
        .filter(Service.id == service_id, Service.clinic_id == hasta.clinic_id, Service.is_active == True)
        .first()
    )
    if not hizmet:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Seçilen hizmet kliniğinizde bulunmamaktadır veya pasif durumdadır.",
        )

    # 3. Mevcut hesaplama motorunu çağır
    return availability_service.uygun_randevu_saatlerini_getir(
        db=db,
        klinik_id=hasta.clinic_id,
        doktor_id=doctor_id,
        hizmet_id=service_id,
        hedef_tarih=target_date,
    )


@router.get("/notifications/me", response_model=List[NotificationResponse])
def hastanin_bildirimlerini_listele(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Hasta kullanıcısının kendi bildirimlerini listeler.
    Yalnızca IN_APP kanalındaki veya hastanın erişebileceği kendi bildirim kayıtları döner.
    """
    bildirimler = (
        db.query(Notification)
        .filter(Notification.user_id == mevcut_kullanici.id)
        .order_by(Notification.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    result = []
    for b in bildirimler:
        resp = NotificationResponse.model_validate(b)
        resp.masked_recipient = mask_recipient_value(b.recipient)
        result.append(resp)
    return result


@router.get("/notifications/me/unread-count")
def hastanin_okunmamis_bildirim_sayisi(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Hastanın okunmamış bildirim sayısını döndürür.
    """
    sayi = (
        db.query(Notification)
        .filter(
            Notification.user_id == mevcut_kullanici.id,
            Notification.is_read == False,
        )
        .count()
    )
    return {"unread_count": sayi}


@router.patch("/notifications/{notification_id}/read", response_model=NotificationResponse)
def bildirimi_okundu_isaretle(
    notification_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Belirli bir bildirimi okundu olarak işaretler.
    """
    bildirim = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.user_id == mevcut_kullanici.id,
        )
        .first()
    )
    if not bildirim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bildirim bulunamadı veya erişim yetkiniz yok.",
        )
    bildirim.is_read = True
    db.commit()
    db.refresh(bildirim)
    resp = NotificationResponse.model_validate(bildirim)
    resp.masked_recipient = mask_recipient_value(bildirim.recipient)
    return resp


@router.patch("/notifications/read-all")
def tum_bildirimleri_okundu_isaretle(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Hastaya ait tüm okunmamış bildirimleri okundu olarak işaretler.
    """
    db.query(Notification).filter(
        Notification.user_id == mevcut_kullanici.id,
        Notification.is_read == False,
    ).update({"is_read": True}, synchronize_session=False)
    db.commit()
    return {"message": "Tüm bildirimler okundu olarak işaretlendi."}


@router.get(
    "/patients/me/preferences",
    response_model=PatientPreferenceResponse,
    dependencies=[Depends(check_rate_limit("patient_pref", limit_per_minute=30))],
)
def hasta_iletisim_tercihlerini_getir(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Oturum açmış hastanın iletişim tercihlerini getirir.
    """
    hasta = hasta_profilini_getir(db, kullanici=mevcut_kullanici)
    return patient_preference_service.get_patient_preference(db=db, patient=hasta)


@router.patch(
    "/patients/me/preferences",
    response_model=PatientPreferenceResponse,
    dependencies=[Depends(check_rate_limit("patient_pref_mut", limit_per_minute=20))],
)
def hasta_iletisim_tercihlerini_guncelle(
    tercih_guncelleme: PatientPreferenceUpdate,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_hasta_getir),
) -> Any:
    """
    Oturum açmış hastanın iletişim tercihlerini günceller ve denetim izi (audit) üretir.
    """
    hasta = hasta_profilini_getir(db, kullanici=mevcut_kullanici)
    return patient_preference_service.update_patient_preference(
        db=db,
        patient=hasta,
        update_data=tercih_guncelleme,
        actor_user=mevcut_kullanici,
    )
