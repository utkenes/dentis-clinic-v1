import secrets
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from app.core.config import settings


class ProviderSendResult:
    SUCCESS = "SUCCESS"
    TRANSIENT_FAILURE = "TRANSIENT_FAILURE"
    PERMANENT_FAILURE = "PERMANENT_FAILURE"


class CommunicationProvider(ABC):
    """
    Kanal bağımsız iletişim sağlayıcı soyutlaması.
    """

    @abstractmethod
    def send_message(
        self,
        recipient: str,
        subject: Optional[str],
        body: str,
        channel: str,
    ) -> Dict[str, Any]:
        """
        Mesajı kanala (EMAIL, SMS, IN_APP) gönderir ve sağlayıcı yanıtını döndürür.
        """
        pass


class DevelopmentEmailProvider(CommunicationProvider):
    """
    Geliştirme ve test ortamı için E-posta sağlayıcısı.
    Gerçek dış ağ trafiği oluşturmaz; gönderimleri test uyumlu olarak yakalar.
    """

    def send_message(
        self,
        recipient: str,
        subject: Optional[str],
        body: str,
        channel: str,
    ) -> Dict[str, Any]:
        provider_msg_id = f"dev_email_{secrets.token_hex(8)}"
        return {
            "status": ProviderSendResult.SUCCESS,
            "provider_name": "DevelopmentEmailProvider",
            "provider_message_id": provider_msg_id,
            "error_code": None,
            "error_message_safe": None,
        }


class MockSmsProvider(CommunicationProvider):
    """
    Geliştirme ve test ortamı için SMS sağlayıcısı.
    """

    def send_message(
        self,
        recipient: str,
        subject: Optional[str],
        body: str,
        channel: str,
    ) -> Dict[str, Any]:
        if "invalid_phone" in recipient.lower():
            return {
                "status": ProviderSendResult.PERMANENT_FAILURE,
                "provider_name": "MockSmsProvider",
                "provider_message_id": None,
                "error_code": "INVALID_RECIPIENT",
                "error_message_safe": "Geçersiz telefon numarası formatı.",
            }

        provider_msg_id = f"mock_sms_{secrets.token_hex(8)}"
        return {
            "status": ProviderSendResult.SUCCESS,
            "provider_name": "MockSmsProvider",
            "provider_message_id": provider_msg_id,
            "error_code": None,
            "error_message_safe": None,
        }


class InAppProvider(CommunicationProvider):
    """
    Uygulama içi bildirim sağlayıcısı.
    """

    def send_message(
        self,
        recipient: str,
        subject: Optional[str],
        body: str,
        channel: str,
    ) -> Dict[str, Any]:
        return {
            "status": ProviderSendResult.SUCCESS,
            "provider_name": "InAppProvider",
            "provider_message_id": f"in_app_{secrets.token_hex(8)}",
            "error_code": None,
            "error_message_safe": None,
        }


def get_communication_provider(channel: str) -> CommunicationProvider:
    channel_upper = channel.upper()
    if channel_upper == "EMAIL":
        return DevelopmentEmailProvider()
    elif channel_upper == "SMS":
        return MockSmsProvider()
    else:
        return InAppProvider()
