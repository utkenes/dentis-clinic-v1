import time
from collections import defaultdict
from typing import Dict, List, Tuple
from fastapi import HTTPException, Request, status
from app.core.config import settings


class CentralizedRateLimiter:
    """
    Kritik güvenlik ve kimlik doğrulama uç noktaları için merkezi oran sınırlayıcı (Rate Limiter).
    /auth/login, /auth/password-reset-request, /auth/password-reset-confirm, /admin/invitations/accept
    gibi hassas rotaları kaba kuvvet (brute-force) ve kötüye kullanıma karşı korur.
    """

    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        # Storage: endpoint_key -> list of timestamps
        self._requests: Dict[str, List[float]] = defaultdict(list)

    def check_rate_limit(self, key: str) -> None:
        """
        Geçerli key (IP adresi veya endpoint+IP) için istek oranını kontrol eder.
        Limit aşıldıysa 429 Too Many Requests istisnası fırlatır.
        """
        now = time.time()
        timestamps = self._requests[key]

        # Evict old timestamps outside sliding window
        valid_timestamps = [t for t in timestamps if now - t < self.window_seconds]
        self._requests[key] = valid_timestamps

        if len(valid_timestamps) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Çok fazla başarısız istek gönderildi. Lütfen bir süre sonra tekrar deneyiniz.",
            )

        self._requests[key].append(now)

    def reset_key(self, key: str) -> None:
        """
        Başarılı işlem sonrasında sayacı sıfırlar.
        """
        if key in self._requests:
            del self._requests[key]


# Global rate limiters
auth_rate_limiter = CentralizedRateLimiter(max_requests=10, window_seconds=60)
password_reset_rate_limiter = CentralizedRateLimiter(max_requests=5, window_seconds=60)
invitation_rate_limiter = CentralizedRateLimiter(max_requests=10, window_seconds=60)


def check_rate_limit(key: str = "default", limit_per_minute: int = 60):
    """
    Geriye dönük uyumluluk için FastAPI bağımlılık fabrikası (Dependency Factory).
    """
    def dependency(request: Request = None):
        ip = request.client.host if (request and request.client) else "unknown"
        full_key = f"{key}:{ip}"
        auth_rate_limiter.check_rate_limit(full_key)
    return dependency


