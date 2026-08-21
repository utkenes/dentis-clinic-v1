"""
In-Memory Rate Limiter (Süreç İçi Oran Sınırlayıcı).

===================================================================================
SINGLE-INSTANCE ONLY LIMITATION WARNING:
-----------------------------------------------------------------------------------
This in-memory rate limiter operates locally per application process.
Prior to scaling horizontally across multiple worker nodes, serverless instances,
or container replicas, it MUST be replaced with a distributed rate limiting
implementation (such as a Redis-backed sliding window / token bucket algorithm).
===================================================================================
"""

import time
from collections import defaultdict
from typing import Dict, List
from fastapi import Request, HTTPException, status
from app.core.config import settings


class InMemoryRateLimiter:
    """
    Kullanıcı IP adresi ve uç nokta öneki bazında sliding window oran sınırlaması yürütür.
    """
    def __init__(self):
        # key -> list of timestamps
        self._requests: Dict[str, List[float]] = defaultdict(list)

    def check(self, key: str, limit: int, window_seconds: int = 60) -> bool:
        now = time.time()
        cutoff = now - window_seconds

        # Clean old timestamps
        timestamps = [t for t in self._requests[key] if t > cutoff]
        self._requests[key] = timestamps

        if len(timestamps) >= limit:
            return False

        self._requests[key].append(now)
        return True

    def clear(self):
        self._requests.clear()


limiter_instance = InMemoryRateLimiter()


def check_rate_limit(
    key_prefix: str,
    limit_per_minute: int = 60,
):
    """
    FastAPI Bağımlılık Enjeksiyonu Fonksiyonu (Dependency).
    """
    def dependency(request: Request):
        client_ip = request.client.host if request.client else "127.0.0.1"
        key = f"{key_prefix}:{client_ip}"
        
        # Override limit if set in config
        effective_limit = min(limit_per_minute, settings.RATE_LIMIT_PER_MINUTE)
        
        if not limiter_instance.check(key=key, limit=effective_limit, window_seconds=60):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Çok fazla istek gönderildi. Lütfen bir süre sonra tekrar deneyiniz.",
            )

    return dependency
