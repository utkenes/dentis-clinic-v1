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

# Request ID Correlation Middleware
app.add_middleware(RequestIDMiddleware)

# Trusted Host Middleware (Güvenilir Sunucu Başlıkları)
if settings.ALLOWED_HOSTS and "*" not in settings.ALLOWED_HOSTS:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)

# CORS Middleware (Köken Yapılandırması)
cors_origins = settings.BACKEND_CORS_ORIGINS if settings.BACKEND_CORS_ORIGINS else ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Unhandled Exception Handler (Güvenli Hata Yanıtları)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    req_id = getattr(request.state, "request_id", "N/A")
    logger.error(f"Unhandled Exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Sunucuda beklenmeyen bir iç hata oluştu.",
            "request_id": req_id,
        },
    )

# API v1 Yönlendiricisini Ekle
app.include_router(api_router, prefix=settings.API_V1_STR)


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
