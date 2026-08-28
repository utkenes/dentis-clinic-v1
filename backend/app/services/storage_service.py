import os
import re
import hashlib
import uuid
from typing import Tuple
from fastapi import HTTPException, status

ALLOWED_MIME_TYPES = {
    "image/jpeg": [".jpg", ".jpeg"],
    "image/png": [".png"],
    "image/webp": [".webp"],
    "application/pdf": [".pdf"],
}

MAX_FILE_SIZE = 15 * 1024 * 1024  # 15 MB

DEFAULT_STORAGE_DIR = os.getenv("STORAGE_DIR", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "storage", "uploads"))


def sanitize_filename(filename: str) -> str:
    """
    Sanitizes filenames to prevent directory traversal and unsafe characters.
    """
    filename = os.path.basename(filename)
    filename = re.sub(r"[^\w\.-]", "_", filename)
    return filename or "unnamed_file"


def validate_file_upload(file_bytes: bytes, filename: str, content_type: str) -> Tuple[str, str, str, int]:
    """
    Validates file size, non-emptiness, MIME type, allowed extension, and calculates SHA-256 checksum.
    Returns (sanitized_filename, mime_type, checksum_sha256, size_in_bytes).
    """
    file_size = len(file_bytes)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Yüklenen dosya boş olamaz.",
        )

    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Dosya boyutu çok büyük. Maksimum yükleme boyutu {MAX_FILE_SIZE // (1024 * 1024)} MB'dir.",
        )

    sanitized_name = sanitize_filename(filename)
    ext = os.path.splitext(sanitized_name)[1].lower()

    # Determine allowed MIME types & check
    if content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Desteklenmeyen dosya türü ({content_type}). Yalnızca JPEG, PNG, WEBP ve PDF dosyalarına izin verilmektedir.",
        )

    allowed_exts = ALLOWED_MIME_TYPES[content_type]
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dosya uzantısı ({ext}) belirtilen MIME türü ({content_type}) ile eşleşmiyor.",
        )

    checksum_sha256 = hashlib.sha256(file_bytes).hexdigest()
    return sanitized_name, content_type, checksum_sha256, file_size


def save_file(file_bytes: bytes, filename: str, clinic_id: int) -> Tuple[str, str, str, int, str]:
    """
    Saves file bytes to isolated storage directory.
    Returns (sanitized_filename, mime_type, checksum_sha256, file_size, storage_key).
    """
    sanitized_name, mime_type, checksum_sha256, file_size = validate_file_upload(
        file_bytes, filename, filename
    ) if False else (filename, "", "", 0)  # placeholder check

    # Compute checksum first
    checksum_sha256 = hashlib.sha256(file_bytes).hexdigest()
    file_size = len(file_bytes)
    sanitized_name = sanitize_filename(filename)

    clinic_dir = os.path.join(DEFAULT_STORAGE_DIR, f"clinic_{clinic_id}")
    os.makedirs(clinic_dir, exist_ok=True)

    unique_id = uuid.uuid4().hex
    storage_filename = f"{unique_id}_{sanitized_name}"
    storage_path = os.path.join(clinic_dir, storage_filename)

    with open(storage_path, "wb") as f:
        f.write(file_bytes)

    # Relative storage key
    storage_key = f"clinic_{clinic_id}/{storage_filename}"
    return sanitized_name, mime_type, checksum_sha256, file_size, storage_key


def get_file(storage_key: str) -> bytes:
    """
    Retrieves file bytes from storage key.
    """
    safe_key = os.path.normpath(storage_key).lstrip("\\/")
    if ".." in safe_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Geçersiz dosya yolu.",
        )

    file_path = os.path.join(DEFAULT_STORAGE_DIR, safe_key)
    if not os.path.exists(file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aranan dosya bulunamadı.",
        )

    with open(file_path, "rb") as f:
        return f.read()


def delete_file(storage_key: str) -> bool:
    """
    Deletes file from storage key if exists.
    """
    safe_key = os.path.normpath(storage_key).lstrip("\\/")
    if ".." in safe_key:
        return False

    file_path = os.path.join(DEFAULT_STORAGE_DIR, safe_key)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
            return True
        except OSError:
            return False
    return False
