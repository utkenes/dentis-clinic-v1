from typing import Any
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.api.deps import mevcut_kullaniciyi_getir
from app.models.user import User
from app.services import document_service

router = APIRouter()


@router.get("/{document_id}/file")
def güvenli_belge_dosyasi_indir(
    document_id: int,
    db: Session = Depends(veritabani_oturumu_al),
    mevcut_kullanici: User = Depends(mevcut_kullaniciyi_getir),
) -> Any:
    """
    Kullanıcı ve klinik yetkilerine sahip oturum açmış kullanıcılar için dosya akışı sağlar.
    Hastalar sadece patient_visible=True olan kendi belgelerini indirebilir.
    """
    file_bytes, mime_type, file_name = document_service.download_document_file(
        db=db, request_user=mevcut_kullanici, document_id=document_id
    )

    headers = {
        "Content-Disposition": f'inline; filename="{file_name}"',
        "Content-Type": mime_type,
    }
    return Response(content=file_bytes, media_type=mime_type, headers=headers)
