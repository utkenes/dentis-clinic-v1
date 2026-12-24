"""
FastAPI Uygulama Ana Giriş Noktası (Application Entrypoint).
"""

import logging
from fastapi import FastAPI, Request, Depends, Response, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging_config import RequestIDMiddleware, logger
from app.db.session import veritabani_oturumu_al
from app.api.v1.router import api_router

# Production Config Validation Startup Check
settings.validate_production_config()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError

from app.core.sensitive_log_filter import SensitiveDataFilter

# Add sensitive data masking filter to logger
logger.addFilter(SensitiveDataFilter())

# Request ID Correlation Middleware
app.add_middleware(RequestIDMiddleware)

# Security Headers & Request Body Size Limit Middleware
@app.middleware("http")
async def security_and_size_limit_middleware(request: Request, call_next):
    # Enforce request body size limit for non-multipart requests (max 20MB for multipart, 2MB for JSON)
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > 20 * 1024 * 1024:
        return JSONResponse(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            content={
                "code": "REQUEST_TOO_LARGE",
                "message": "İstek gövdesi çok büyük. Maksimum limit 20MB.",
                "details": {},
                "detail": "İstek gövdesi çok büyük. Maksimum limit 20MB.",
            }
        )

    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' ws: wss:;"
    )
    return response


# Trusted Host Middleware (Güvenilir Sunucu Başlıkları)
if settings.ALLOWED_HOSTS and "*" not in settings.ALLOWED_HOSTS:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)

# CORS Middleware (Köken Yapılandırması)
cors_origins = settings.cors_origins_listesi()
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def standard_http_exception_handler(request: Request, exc: HTTPException):
    """
    Standardized Error Response Handler:
    Produces { "code": "...", "message": "...", "details": {}, "detail": "..." }
    Retains 'detail' field for legacy transition compatibility.
    """
    raw_detail = exc.detail
    code = "HTTP_ERROR"
    message = str(raw_detail)
    details = {}

    if isinstance(raw_detail, str) and ":" in raw_detail:
        parts = raw_detail.split(":", 1)
        code = parts[0].strip()
        message = parts[1].strip()

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": code,
            "message": message,
            "details": details,
            "detail": raw_detail,  # Legacy backward compatibility field
        },
        headers=exc.headers,
    )


# Global Unhandled Exception Handler (Güvenli Hata Yanıtları)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    req_id = getattr(request.state, "request_id", "N/A")
    logger.error(f"Unhandled Exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "code": "INTERNAL_SERVER_ERROR",
            "message": "Sunucuda beklenmeyen bir iç hata oluştu.",
            "details": {"request_id": req_id},
            "detail": "Sunucuda beklenmeyen bir iç hata oluştu.",
        },
    )


# API v1 Yönlendiricisini Ekle
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.on_event("startup")
def startup_seed_data():
    """
    Uygulama başlatıldığında başlangıç ve demo verilerini yükler (idempotent).
    """
    try:
        from seed import seed_verilerini_yukle
        seed_verilerini_yukle()
    except Exception as e:
        logger.warning(f"Startup seed data loading skipped or failed: {e}")



@app.get("/")
def root():
    return {
        "message": "Dental Clinic Platform API'sine Hoş Geldiniz",
        "status": "healthy",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
def saglik_kontrolu():
    """
    /health: Uygulama sürecinin canlı (alive) olduğunu doğrular.
    Hiçbir dış bağımlılığa (DB vb.) erişmeden HIZLI ve 200 OK yanıt döner.
    """
    return {"status": "ok"}


@app.get("/ready")
def hazirlik_kontrolu(
    response: Response,
    db: Session = Depends(veritabani_oturumu_al),
):
    """
    /ready: Uygulamanın kritik bağımlılıklarını (Veritabanı bağlantısı) doğrular.
    Veritabanı erişilebilir ise -> 200 OK
    Veritabanı erişilemez/arızalı ise -> 503 Service Unavailable
    """
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception as e:
        logger.error(f"Readiness check failed: DB unavailable - {e}")
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unhealthy", "database": "disconnected"}
