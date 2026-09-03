from abc import ABC, abstractmethod
from typing import Dict, Any
from fastapi import HTTPException, status
from app.core.config import settings


class FileScanResult:
    CLEAN = "CLEAN"
    REJECTED = "REJECTED"
    FAILED = "FAILED"


class FileSecurityScanner(ABC):
    """
    Antivirüs / Anti-malware dosya tarama soyutlaması.
    """

    @abstractmethod
    def scan_bytes(self, file_bytes: bytes, filename: str) -> str:
        """
        Dosya içeriğini tarar ve 'CLEAN', 'REJECTED' veya 'FAILED' durum kodu döndürür.
        """
        pass


class NoOpFileSecurityScanner(FileSecurityScanner):
    """
    Geliştirme ve test ortamı için varsayılan tarayıcı.
    Üretim (production) ortamında kesinlikle yasaktır!
    """

    def scan_bytes(self, file_bytes: bytes, filename: str) -> str:
        if settings.ENVIRONMENT.lower() == "production":
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="SECURITY_POLICY_VIOLATION: Production ortamında NoOp tarayıcı kullanılamaz. Gerçek bir antivirüs servisi yapılandırılmalıdır.",
            )
        return FileScanResult.CLEAN


def get_file_scanner() -> FileSecurityScanner:
    provider = settings.SECURITY_SCANNER_PROVIDER.lower()
    if provider == "noop":
        return NoOpFileSecurityScanner()
    # Placeholder for future ClamAV / Cloud Anti-malware integrations
    return NoOpFileSecurityScanner()
