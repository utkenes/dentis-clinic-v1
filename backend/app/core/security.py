"""
Güvenlik Hizmetleri: Şifreleme, Hashleme ve JWT İşlemleri.

Bu modül kullanıcının şifrelerini bcrypt ile güvenli bir şekilde hashler,
girilen şifreleri doğrular ve JWT erişim token'ı üretip çözümler.
"""

import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Any, Union, Dict
import bcrypt
from fastapi import HTTPException, status
from jose import jwt, JWTError
from app.core.config import settings


COMMON_WEAK_PASSWORDS = {
    "123456", "password", "qwerty", "12345678", "123456789", "admin123", "pass123", "dentis123"
}


def validate_password_strength(sifre: str) -> None:
    """
    Parola gücünü merkezi olarak doğrular:
    - En az 8 karakter, en fazla 128 karakter
    - Basit ve zayıf şifrelerin engellenmesi
    """
    if not sifre or len(sifre) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Şifre en az 8 karakter uzunluğunda olmalıdır.",
        )
    if len(sifre) > 128:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Şifre en fazla 128 karakter olabilir.",
        )
    if sifre.lower() in COMMON_WEAK_PASSWORDS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Şifre çok yaygın ve zayıf. Lütfen daha güvenli bir şifre seçiniz.",
        )


def hash_token(token: str) -> str:
    """
    Hassas sıfırlama token'larının SHA-256 hash değerini hesaplar.
    Plaintext token asla veritabanında saklanmaz.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def do_passwords_match_constant_time(val1: str, val2: str) -> bool:
    """
    Zamanlama saldırılarına karşı sabit zamanlı karakter karşılaştırması.
    """
    return hmac.compare_digest(val1.encode("utf-8"), val2.encode("utf-8"))


def verify_file_magic_bytes(file_bytes: bytes, extension: str) -> bool:
    """
    MIME spoofing saldırılarına karşı dosya ilk byte imzalarını (magic bytes) doğrular.
    """
    if not file_bytes:
        return False
    ext = extension.strip().lower().lstrip(".")

    if ext == "pdf":
        return file_bytes.startswith(b"%PDF-")
    elif ext in ("jpg", "jpeg"):
        return file_bytes.startswith(b"\xff\xd8\xff")
    elif ext == "png":
        return file_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    elif ext == "dcm":
        # DICOM files contain 'DICM' signature at offset 128
        if len(file_bytes) >= 132 and file_bytes[128:132] == b"DICM":
            return True
        # Allow raw DICOM dataset headers starting with 0x0002 or 0x0008
        return len(file_bytes) > 4 and file_bytes[:2] in (b"\x02\x00", b"\x08\x00")
    
    # Generic binary fallback for non-script safe files
    return True


def sifre_hashle(sifre: str) -> str:
    """
    Düz metin şifreyi bcrypt algoritması kullanarak hashler.
    Bcrypt maksimum 72 byte uzunluğu desteklediğinden utf-8 byte dönüşümü yapılarak güvenli hash üretilir.
    """
    sifre_bytes = sifre.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(sifre_bytes, salt)
    return hashed.decode("utf-8")


def sifre_dogrula(plain_sifre: str, hashed_sifre: str) -> bool:
    """
    Girilen düz metin şifre ile veritabanındaki hashlenmiş şifreyi karşılaştırır.
    """
    try:
        plain_bytes = plain_sifre.encode("utf-8")[:72]
        hashed_bytes = hashed_sifre.encode("utf-8")
        return bcrypt.checkpw(plain_bytes, hashed_bytes)
    except Exception:
        return False


def erisim_tokeni_olustur(
    veri: Dict[str, Any], suresi_dakika: Union[int, None] = None
) -> str:
    """
    Kullanıcı kimlik bilgileri ve yetkileri içeren imzalı JWT erişim token'ı oluşturur.
    
    JWT İçeriğinde Saklanan İddialar (Claims):
    - sub: Kullanıcı ID
    - role: PATIENT | STAFF | ADMIN | DOCTOR | CLINIC_OWNER | PLATFORM_ADMIN
    - clinic_id: Kullanıcının bağlı olduğu klinik ID
    - auth_version: Kullanıcı oturum versiyonu (deterministik iptal için)
    - exp: Expiration zamanı
    """
    kopyalanan_veri = veri.copy()
    if "auth_version" not in kopyalanan_veri:
        kopyalanan_veri["auth_version"] = 1

    if suresi_dakika:
        son_kullanma = datetime.now(timezone.utc) + timedelta(minutes=suresi_dakika)
    else:
        son_kullanma = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    kopyalanan_veri.update({"exp": son_kullanma, "iat": datetime.now(timezone.utc)})
    
    # HS256 algoritması ve gizli anahtar ile token imzalanır
    encode_edilmis_jwt = jwt.encode(
        kopyalanan_veri, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encode_edilmis_jwt


def token_cozumle(token: str) -> Dict[str, Any]:
    """
    Gelen JWT token'ını doğrular ve içeriğindeki iddiaları (payload) çözümler.
    Token geçersiz veya süresi dolmuş ise JWTError fırlatır.
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        return payload
    except JWTError as e:
        raise ValueError("Geçersiz veya süresi dolmuş token.") from e

