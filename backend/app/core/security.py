"""
Güvenlik Hizmetleri: Şifreleme, Hashleme ve JWT İşlemleri.

Bu modül kullanıcının şifrelerini bcrypt ile güvenli bir şekilde hashler,
girilen şifreleri doğrular ve JWT erişim token'ı üretip çözümler.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Union, Dict
import bcrypt
from jose import jwt, JWTError
from app.core.config import settings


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
    - role: PATIENT | STAFF | ADMIN
    - clinic_id: Kullanıcının bağlı olduğu klinik ID
    - exp: Expiration zamanı
    """
    kopyalanan_veri = veri.copy()
    
    if suresi_dakika:
        son_kullanma = datetime.now(timezone.utc) + timedelta(minutes=suresi_dakika)
    else:
        son_kullanma = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    kopyalanan_veri.update({"exp": son_kullanma})
    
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
