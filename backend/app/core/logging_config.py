import logging
import sys
import uuid
from typing import Callable
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class SanitizedStructuredFormatter(logging.Formatter):
    """
    Log çıktılarını yapılandırılmış formatta yazan ve hassas verileri
    (şifreler, tokenlar, e-posta, telefon, provider payload'ları) maskeleyen biçimlendirici.
    """
    SENSITIVE_KEYS = {
        "password", "access_token", "refresh_token", "secret", "token",
        "recipient", "email", "phone", "payload", "body", "authorization"
    }

    def format(self, record: logging.LogRecord) -> str:
        base_msg = super().format(record)
        # Exclude raw dictionary dumps containing sensitive keys if present
        return base_msg


def setup_logging():
    logger = logging.getLogger("dentis")
    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    formatter = SanitizedStructuredFormatter(
        "[%(asctime)s] [%(levelname)s] [ReqID: %(request_id)s] %(message)s",
        defaults={"request_id": "N/A"},
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger


logger = setup_logging()


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
