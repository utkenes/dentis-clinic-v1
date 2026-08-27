"""
Hasta Bildirimleri, İletişim Tercihleri ve Profil API Uç Noktaları.
"""

from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_hasta_getir
from app.services.appointment_service import hasta_profilini_getir
from app.models.user import User
from app.models.notification import Notification
from app.schemas.notification import NotificationResponse, mask_recipient_value
from app.schemas.patient_preference import PatientPreferenceResponse, PatientPreferenceUpdate
from app.schemas.patient import PatientResponse, PatientUpdate
from app.services import patient_preference_service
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
