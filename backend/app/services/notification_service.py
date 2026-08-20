"""
Bildirim Servisi ve Sağlayıcı Soyutlaması (Notification Provider Abstraction).

Bu modül randevu bildirimlerini (oluşturuldu, onaylandı, iptal edildi, hatırlatma) soyut bir kanal üzerinden yönetir.
Gelecekte SMS, E-Posta veya Push notification sağlayıcıları bu arayüzü türeterek kolayca entegre edilebilir.
"""

from abc import ABC, abstractmethod
from typing import Optional
from sqlalchemy.orm import Session
from app.models.notification import Notification


class NotificationProvider(ABC):
    @abstractmethod
    def send_notification(
        self,
        db: Session,
        clinic_id: int,
        user_id: int,
        title: str,
        body: str,
        appointment_id: Optional[int] = None,
        event_key: Optional[str] = None,
    ) -> Notification:
        pass


class DatabaseNotificationProvider(NotificationProvider):
    """
    Test ve geliştirme ortamı için bildirimleri veritabanına kaydeden varsayılan sağlayıcı.
    """
    def send_notification(
        self,
        db: Session,
        clinic_id: int,
        user_id: int,
        title: str,
        body: str,
        appointment_id: Optional[int] = None,
        event_key: Optional[str] = None,
    ) -> Notification:
        bildirim = Notification(
            clinic_id=clinic_id,
            user_id=user_id,
            appointment_id=appointment_id,
            title=title,
            body=body,
            event_key=event_key,
            is_read=False,
        )
        db.add(bildirim)
        # db.commit() çağrılmaz; çağıran ana servis transaction'ında commit edilir
        print(f"[NOTIFICATION SENT] User #{user_id} | Title: '{title}' | Key: '{event_key}'")
        return bildirim


# Varsayılan sağlayıcı örneği
default_provider: NotificationProvider = DatabaseNotificationProvider()


def bildirim_olustur(
    db: Session,
    clinic_id: int,
    user_id: int,
    title: str,
    body: str,
    appointment_id: Optional[int] = None,
    event_key: Optional[str] = None,
    provider: Optional[NotificationProvider] = None,
) -> Notification:
    active_provider = provider or default_provider
    return active_provider.send_notification(
        db=db,
        clinic_id=clinic_id,
        user_id=user_id,
        title=title,
        body=body,
        appointment_id=appointment_id,
        event_key=event_key,
    )
