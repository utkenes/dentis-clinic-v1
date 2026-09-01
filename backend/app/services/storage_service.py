import os
import re
import uuid
from typing import Protocol, Tuple
from fastapi import UploadFile, HTTPException, status

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf", ".dcm", ".dicom"}
ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/png",
    "application/pdf",
    "application/dicom",
    "image/dicom",
    "application/octet-stream",
}
MAX_FILE_SIZE_BYTES = 20 * 1024 * 1024  # 20 MB limit


def sanitize_filename(filename: str) -> str:
    """
    Prevents path traversal attacks by stripping directory paths and invalid characters.
    """
    basename = os.path.basename(filename)
    clean_name = re.sub(r"[^\w\.-]", "_", basename)
    return clean_name or "file"


class StorageProvider(Protocol):
    def save_file(self, clinic_id: int, patient_id: int, upload_file: UploadFile) -> Tuple[str, str, int, str]:
        ...

    def delete_file(self, storage_key: str) -> bool:
        ...

    def get_file_path(self, storage_key: str) -> str:
        ...


class LocalStorageProvider:
    """
    Local filesystem storage provider with tenant isolation and security boundaries.
    """
    def __init__(self, base_dir: str = "uploads"):
        self.base_dir = os.path.abspath(base_dir)

    def save_file(self, clinic_id: int, patient_id: int, upload_file: UploadFile) -> Tuple[str, str, int, str]:
        original_name = sanitize_filename(upload_file.filename or "file")
        ext = os.path.splitext(original_name)[1].lower()

        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Desteklenmeyen dosya uzantısı '{ext}'. İzin verilenler: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            )

        mime_type = upload_file.content_type or "application/octet-stream"
        if mime_type not in ALLOWED_MIME_TYPES and not mime_type.startswith("image/"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Desteklenmeyen MIME türü '{mime_type}'."
            )

        # Read file contents and check size
        file_bytes = upload_file.file.read()
        size_bytes = len(file_bytes)
        if size_bytes > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Dosya boyutu çok büyük ({size_bytes // (1024*1024)} MB). Maksimum limit: 20 MB."
            )

        # Target tenant folder: uploads/patients/{clinic_id}/{patient_id}/
        target_dir = os.path.join(self.base_dir, "patients", str(clinic_id), str(patient_id))
        os.makedirs(target_dir, exist_ok=True)

        unique_id = uuid.uuid4().hex[:12]
        file_key = f"{unique_id}_{original_name}"
        full_path = os.path.join(target_dir, file_key)

        with open(full_path, "wb") as f:
            f.write(file_bytes)

        rel_storage_key = os.path.relpath(full_path, self.base_dir).replace("\\", "/")
        return original_name, rel_storage_key, size_bytes, mime_type

    def delete_file(self, storage_key: str) -> bool:
        full_path = os.path.abspath(os.path.join(self.base_dir, storage_key))
        if not full_path.startswith(self.base_dir):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz dosya yolu.")
        if os.path.exists(full_path):
            os.remove(full_path)
            return True
        return False

    def get_file_path(self, storage_key: str) -> str:
        full_path = os.path.abspath(os.path.join(self.base_dir, storage_key))
        if not full_path.startswith(self.base_dir):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Geçersiz dosya yolu.")
        if not os.path.exists(full_path):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Fiziksel dosya bulunamadı.")
        return full_path


storage_provider = LocalStorageProvider()
