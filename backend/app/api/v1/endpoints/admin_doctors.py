"""
Yönetim (Admin & Staff) Doktor, Çalışma Planı ve İzin Uç Noktaları.

Bu modül /admin/doctors, /admin/schedules ve /admin/time-off uç noktalarını yönetir.
"""

from typing import List, Any, Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_personel_getir, mevcut_admin_getir, get_user_clinic_id

from app.models.user import User
from app.schemas.doctor import DoktorOlusturIstegi, DoktorGuncelleIstegi, DoktorCevabi
from app.schemas.service import HizmetCevabi
from app.schemas.schedule import (
    CalismaPlaniOlusturIstegi,
    CalismaPlaniCevabi,
    IzinDonemiOlusturIstegi,
    IzinDonemiGuncelleIstegi,
    IzinDonemiCevabi,
)
from app.services import clinic_service

router = APIRouter()


# ----------------------------------------------------
# 1. DOKTOR CRUD UÇ NOKTALARI
# ----------------------------------------------------

@router.get("", response_model=List[DoktorCevabi])
def doktorlari_listele(
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Kliniğe ait tüm doktorları listeler (Personel veya Admin erişebilir).
    """
    return clinic_service.doktorlari_getir(db, klinik_id=get_user_clinic_id(mevcut_personel, db))


@router.get("/{doctor_id}", response_model=DoktorCevabi)
def doktor_detay_getir(
    doctor_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Doktor detaylarını getirir (Personel veya Admin erişebilir).
    """
    return clinic_service.doktor_getir(db, klinik_id=get_user_clinic_id(mevcut_personel, db), doktor_id=doctor_id)


@router.post("", response_model=DoktorCevabi, status_code=status.HTTP_201_CREATED)
def yeni_doktor_olustur(
    doktor_veri: DoktorOlusturIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Yeni doktor ekler (Sadece Admin yetkisi gereklidir).
    Klinik bilgisi oturum açan admin kullanıcısından güvenli bir şekilde alınır.
    """
    return clinic_service.doktor_olustur(db, klinik_id=mevcut_admin.clinic_id, doktor_veri=doktor_veri)


@router.patch("/{doctor_id}", response_model=DoktorCevabi)
def doktor_bilgisi_guncelle(
    doctor_id: int,
    guncelleme_veri: DoktorGuncelleIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Doktor bilgilerini günceller (Sadece Admin).
    """
    return clinic_service.doktor_guncelle(
        db, klinik_id=mevcut_admin.clinic_id, doktor_id=doctor_id, guncelleme_veri=guncelleme_veri
    )


@router.delete("/{doctor_id}", response_model=DoktorCevabi)
def doktoru_pasife_al(
    doctor_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Doktoru pasife alır (Soft delete, Sadece Admin).
    """
    return clinic_service.doktor_pasife_al(db, klinik_id=mevcut_admin.clinic_id, doktor_id=doctor_id)


# ----------------------------------------------------
# 2. DOKTOR - HİZMET EŞLEŞTİRME UÇ NOKTALARI
# ----------------------------------------------------

@router.get("/{doctor_id}/services", response_model=List[HizmetCevabi])
def doktor_hizmetlerini_listele(
    doctor_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Doktorun sunduğu hizmetleri listeler.
    """
    return clinic_service.doktor_hizmetlerini_getir(db, klinik_id=get_user_clinic_id(mevcut_personel, db), doktor_id=doctor_id)


@router.put("/{doctor_id}/services", response_model=DoktorCevabi)
def doktor_hizmetlerini_guncelle(
    doctor_id: int,
    hizmet_idleri: List[int],
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Doktorun sunduğu hizmet listesini günceller (Sadece Admin).
    Çapraz tenant denetimi uygulanır.
    """
    return clinic_service.doktor_hizmetlerini_guncelle(
        db, klinik_id=mevcut_admin.clinic_id, doktor_id=doctor_id, hizmet_idleri=hizmet_idleri
    )


# ----------------------------------------------------
# 3. DOKTOR ÇALIŞMA SAATLERİ (SCHEDULE) UÇ NOKTALARI
# ----------------------------------------------------

@router.get("/{doctor_id}/schedules", response_model=List[CalismaPlaniCevabi])
def doktor_calisma_planlarini_listele(
    doctor_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Doktorun çalışma planını listeler.
    """
    return clinic_service.calisma_planlarini_getir(db, klinik_id=get_user_clinic_id(mevcut_personel, db), doktor_id=doctor_id)


@router.post("/{doctor_id}/schedules", response_model=CalismaPlaniCevabi, status_code=status.HTTP_201_CREATED)
def doktor_calisma_plani_ekle(
    doctor_id: int,
    plan_veri: CalismaPlaniOlusturIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Doktor için çalışma saatleri bloğu ekler (Sadece Admin).
    Saçmalık ve çakışma denetimleri yürütülür.
    """
    return clinic_service.calisma_plani_olustur(
        db, klinik_id=mevcut_admin.clinic_id, doktor_id=doctor_id, plan_veri=plan_veri
    )


@router.delete("/schedules/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
def doktor_calisma_plani_sil(
    schedule_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> None:
    """
    Çalışma planı bloğunu siler (Sadece Admin).
    """
    clinic_service.calisma_plani_sil(db, klinik_id=mevcut_admin.clinic_id, schedule_id=schedule_id)


# ----------------------------------------------------
# 4. DOKTOR İZİN DÖNEMİ (TIME OFF) UÇ NOKTALARI
# ----------------------------------------------------

@router.get("/{doctor_id}/time-off", response_model=List[IzinDonemiCevabi])
def doktor_izinlerini_listele(
    doctor_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Doktor izin dönemlerini listeler.
    """
    return clinic_service.izin_donemlerini_getir(db, klinik_id=mevcut_personel.clinic_id, doktor_id=doctor_id)


@router.post("/{doctor_id}/time-off", response_model=IzinDonemiCevabi, status_code=status.HTTP_201_CREATED)
def doktor_izin_donemi_ekle(
    doctor_id: int,
    izin_veri: IzinDonemiOlusturIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    Doktor izin dönemi ekler (Sadece Admin).
    """
    return clinic_service.izin_donemi_olustur(
        db, klinik_id=mevcut_admin.clinic_id, doktor_id=doctor_id, izin_veri=izin_veri
    )


@router.patch("/time-off/{time_off_id}", response_model=IzinDonemiCevabi)
def doktor_izin_donemi_guncelle(
    time_off_id: int,
    guncelleme_veri: IzinDonemiGuncelleIstegi,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> Any:
    """
    İzin dönemini günceller (Sadece Admin).
    """
    return clinic_service.izin_donemi_guncelle(
        db, klinik_id=mevcut_admin.clinic_id, time_off_id=time_off_id, guncelleme_veri=guncelleme_veri
    )


@router.delete("/time-off/{time_off_id}", status_code=status.HTTP_204_NO_CONTENT)
def doktor_izin_donemi_sil(
    time_off_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_admin: User = Depends(mevcut_admin_getir),
) -> None:
    """
    İzin dönemini siler (Sadece Admin).
    """
    clinic_service.izin_donemi_sil(db, klinik_id=mevcut_admin.clinic_id, time_off_id=time_off_id)


# ----------------------------------------------------
# 5. KLİNİK GENELİ DOKTOR İZİN ONAY SÜRECİ (TIME OFF WORKFLOW)
# ----------------------------------------------------

from app.schemas.doctor_portal import TimeOffRequestResponse, TimeOffApprovalRequest
from app.models.schedule import TimeOffStatus
from app.services import doctor_service


@router.get("/time-off-requests/all", response_model=List[TimeOffRequestResponse])
def admin_tum_doktor_izin_taleplerini_getir(
    status_val: Optional[TimeOffStatus] = None,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Klinikteki tüm doktorların izin taleplerini ve çakışan randevu sayılarını listeler (Admin/Staff).
    """
    return doctor_service.list_admin_time_off_requests(db, clinic_id=mevcut_personel.clinic_id, status_val=status_val)


@router.get("/{doctor_id}/time-off-requests", response_model=List[TimeOffRequestResponse])
def admin_belirli_doktor_izin_taleplerini_getir(
    doctor_id: int,
    status_val: Optional[TimeOffStatus] = None,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Belirli bir doktorun tüm izin taleplerini ve çakışan randevu sayılarını listeler.
    """
    return doctor_service.list_admin_time_off_requests_for_doctor(
        db, clinic_id=mevcut_personel.clinic_id, doctor_id=doctor_id, status_val=status_val
    )


@router.patch("/time-off-requests/{time_off_id}/review", response_model=TimeOffRequestResponse)
def admin_doktor_izin_talebini_degerlendir(
    time_off_id: int,
    istek: TimeOffApprovalRequest,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_personel: User = Depends(mevcut_personel_getir),
) -> Any:
    """
    Doktor izin talebini onaylar (APPROVED) veya reddeder (REJECTED).
    Doktorlar kendi izin taleplerini onaylayamaz.
    """
    return doctor_service.review_admin_time_off_request(
        db=db,
        clinic_id=mevcut_personel.clinic_id,
        request_id=time_off_id,
        reviewer_user=mevcut_personel,
        new_status=istek.status,
        rejection_reason=istek.rejection_reason,
    )

