"""
Billing Webhooks Ingestion Endpoint.
"""

from typing import Any
from fastapi import APIRouter, Depends, Request, Header, HTTPException
from sqlalchemy.orm import Session

from app.db.session import veritabani_oturumu_al
from app.services import webhook_service

router = APIRouter()


@router.post("/{provider}")
async def billing_webhook_isle(
    provider: str,
    request: Request,
    stripe_signature: str = Header(None, alias="Stripe-Signature"),
    db: Session = Depends(veritabani_oturumu_al),
) -> Any:
    """
    Ödeme sağlayıcısından gelen webhook bildirimlerini imzayı doğrulayarak ve idempotency sağlayarak işler.
    """
    raw_body = await request.body()
    try:
        payload = await request.json()
    except Exception:
        payload = {}

    sig_header = stripe_signature or "mock_sig_header"
    event, is_duplicate = webhook_service.process_billing_webhook(
        db=db,
        provider=provider,
        raw_body=raw_body,
        signature_header=sig_header,
        event_payload=payload,
    )

    return {
        "status": "success",
        "provider": provider,
        "event_id": event.provider_event_id,
        "event_status": event.status,
        "is_duplicate": is_duplicate,
    }
