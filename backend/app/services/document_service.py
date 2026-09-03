from typing import Optional, List, Tuple
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import HTTPException, status, UploadFile

from app.models.user import User, UserRole
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.clinical_document import ClinicalDocument, DocumentType
from app.schemas.phase13 import ClinicalDocumentUpdate
from app.services import storage_service, audit_service


from app.core.config import settings
from app.core.security import verify_file_magic_bytes
from app.services.file_scanner_service import get_file_scanner, FileScanResult


def upload_clinical_document(
    db: Session,
    actor_user: User,
    patient_id: int,
    file_bytes: bytes,
    filename: str,
    mime_type: str,
    document_type: DocumentType,
    title: str,
    description: Optional[str] = None,
    appointment_id: Optional[int] = None,
    doctor_id: Optional[int] = None,
    patient_visible: bool = False,  # Default False per security directive
    tooth_number: Optional[str] = None,
) -> ClinicalDocument:
    # 0. Platform Admin Isolation Check
    if actor_user.role == UserRole.PLATFORM_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PLATFORM_ADMIN rolündeki kullanıcılar hasta klinik belgelerine doğrudan erişemez veya belge yükleyemez.",
        )

    # 1. Size Validation
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"UPLOAD_TOO_LARGE: Dosya boyutu {settings.MAX_UPLOAD_SIZE_MB}MB limitini aşmaktadır.",
        )

    # 2. Extension and Magic Bytes Signature Check
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    if ext not in settings.ALLOWED_UPLOAD_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"UNSUPPORTED_FILE_TYPE: Desteklenmeyen dosya uzantısı (.{ext}).",
        )

    if not verify_file_magic_bytes(file_bytes=file_bytes, extension=ext):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="UNSUPPORTED_FILE_TYPE: Dosya uzantısı ile gerçek dosya içeriği (magic bytes) uyuşmamaktadır.",
        )

    # 3. Security Scanner Check
    scanner = get_file_scanner()
    scan_result = scanner.scan_bytes(file_bytes=file_bytes, filename=filename)
    if scan_result == FileScanResult.REJECTED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="FILE_SECURITY_REJECTED: Dosya güvenlik taramasından geçemedi ve reddedildi.",
        )

    patient = db.query(Patient).filter(
        Patient.id == patient_id,
        Patient.clinic_id == actor_user.clinic_id,
    ).first()
    if not patient:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hasta bulunamadı.")

    # Process & save file via storage service
    sanitized_name, valid_mime, checksum_sha256, file_size, storage_key = storage_service.save_file(
        file_bytes=file_bytes,
        filename=filename,
        clinic_id=actor_user.clinic_id,
    )

    doc = ClinicalDocument(
        clinic_id=actor_user.clinic_id,
        patient_id=patient.id,
        appointment_id=appointment_id,
        doctor_id=doctor_id,
        uploaded_by_user_id=actor_user.id,
        document_type=document_type,
        title=title.strip(),
        description=description.strip() if description else None,
        file_name=sanitized_name,
        storage_key=storage_key,
        mime_type=valid_mime or mime_type,
        file_size=file_size,
        checksum_sha256=checksum_sha256,
        patient_visible=patient_visible,
        tooth_number=tooth_number,
        is_deleted=False,
    )
    db.add(doc)
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=actor_user.clinic_id,
        actor_user=actor_user,
        action="CLINICAL_DOCUMENT_UPLOAD",
        entity_type="CLINICAL_DOCUMENT",
        entity_id=doc.id,
        new_values={
            "document_type": document_type.value,
            "title": title,
            "patient_visible": patient_visible,
            "checksum_sha256": checksum_sha256,
        },
    )

    db.commit()
    db.refresh(doc)
    return doc



def get_patient_documents(
    db: Session,
    request_user: User,
    target_patient_id: Optional[int] = None,
    document_type: Optional[str] = None,
    appointment_id: Optional[int] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> List[ClinicalDocument]:
    query = db.query(ClinicalDocument).filter(
        ClinicalDocument.clinic_id == request_user.clinic_id,
        ClinicalDocument.is_deleted == False,
    )

    if request_user.role == UserRole.PATIENT:
        patient = db.query(Patient).filter(Patient.user_id == request_user.id, Patient.clinic_id == request_user.clinic_id).first()
        if not patient:
            return []
        query = query.filter(
            ClinicalDocument.patient_id == patient.id,
            ClinicalDocument.patient_visible == True,  # Strict patient visibility check
        )
    elif target_patient_id:
        query = query.filter(ClinicalDocument.patient_id == target_patient_id)

    if document_type:
        query = query.filter(ClinicalDocument.document_type == document_type)

    if appointment_id:
        query = query.filter(ClinicalDocument.appointment_id == appointment_id)

    if date_from:
        try:
            dt_from = datetime.fromisoformat(date_from)
            query = query.filter(ClinicalDocument.document_date >= dt_from)
        except ValueError:
            pass

    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to)
            query = query.filter(ClinicalDocument.document_date <= dt_to)
        except ValueError:
            pass

    return query.order_by(ClinicalDocument.document_date.desc()).all()


def get_document_by_id(db: Session, request_user: User, document_id: int) -> ClinicalDocument:
    if request_user.role == UserRole.PLATFORM_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PLATFORM_ADMIN rolündeki kullanıcılar hasta klinik belgelerine erişemez.",
        )

    doc = db.query(ClinicalDocument).filter(
        ClinicalDocument.id == document_id,
        ClinicalDocument.clinic_id == request_user.clinic_id,
        ClinicalDocument.is_deleted == False,
    ).first()


    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Klinik belge bulunamadı.")

    if request_user.role == UserRole.PATIENT:
        patient = db.query(Patient).filter(Patient.user_id == request_user.id, Patient.clinic_id == request_user.clinic_id).first()
        if not patient or doc.patient_id != patient.id or not doc.patient_visible:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bu belgeyi görüntüleme yetkiniz bulunmamaktadır.")

    return doc


def download_document_file(db: Session, request_user: User, document_id: int) -> Tuple[bytes, str, str]:
    doc = get_document_by_id(db, request_user, document_id)
    content, mime_type, filename = storage_service.get_file(doc.storage_key)
    return content, doc.mime_type or mime_type, doc.file_name or filename



def update_document_metadata(
    db: Session,
    actor_user: User,
    document_id: int,
    update_data: ClinicalDocumentUpdate,
) -> ClinicalDocument:
    doc = get_document_by_id(db, actor_user, document_id)
    old_values = {"title": doc.title, "patient_visible": doc.patient_visible}

    if update_data.title is not None:
        doc.title = update_data.title.strip()
    if update_data.description is not None:
        doc.description = update_data.description.strip()
    if update_data.patient_visible is not None:
        doc.patient_visible = update_data.patient_visible
    if update_data.tooth_number is not None:
        doc.tooth_number = update_data.tooth_number

    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=actor_user.clinic_id,
        actor_user=actor_user,
        action="CLINICAL_DOCUMENT_UPDATE",
        entity_type="CLINICAL_DOCUMENT",
        entity_id=doc.id,
        old_values=old_values,
        new_values={"title": doc.title, "patient_visible": doc.patient_visible},
    )

    db.commit()
    db.refresh(doc)
    return doc


def soft_delete_document(db: Session, actor_user: User, document_id: int) -> bool:
    doc = get_document_by_id(db, actor_user, document_id)
    doc.is_deleted = True
    db.flush()

    audit_service.log_audit(
        db=db,
        clinic_id=actor_user.clinic_id,
        actor_user=actor_user,
        action="CLINICAL_DOCUMENT_DELETE",
        entity_type="CLINICAL_DOCUMENT",
        entity_id=doc.id,
        old_values={"title": doc.title},
        new_values={"is_deleted": True},
    )

    db.commit()
    return True
