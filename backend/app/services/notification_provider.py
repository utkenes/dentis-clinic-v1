from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, Optional
from app.models.notification import Notification, NotificationChannel


@dataclass
class NotificationProviderResult:
    success: bool
    provider_message_id: Optional[str] = None
    failure_reason: Optional[str] = None


class NotificationProvider(ABC):
    @abstractmethod
    def send(self, notification: Notification) -> NotificationProviderResult:
        """
        External delivery method for a single notification record.
        MUST NOT perform database transactions internally.
        """
        pass


class InAppNotificationProvider(NotificationProvider):
    def send(self, notification: Notification) -> NotificationProviderResult:
        return NotificationProviderResult(
            success=True,
            provider_message_id=f"in_app_{notification.id}",
        )


class EmailNotificationProvider(NotificationProvider):
    def __init__(self, should_fail: bool = False, fail_reason: str = "SMTP connection timeout"):
        self.should_fail = should_fail
        self.fail_reason = fail_reason

    def send(self, notification: Notification) -> NotificationProviderResult:
        if self.should_fail:
            return NotificationProviderResult(
                success=False,
                failure_reason=self.fail_reason,
            )
        return NotificationProviderResult(
            success=True,
            provider_message_id=f"email_msg_{notification.id}",
        )


class SmsNotificationProvider(NotificationProvider):
    def __init__(self, should_fail: bool = False, fail_reason: str = "SMS gateway unreachable"):
        self.should_fail = should_fail
        self.fail_reason = fail_reason

    def send(self, notification: Notification) -> NotificationProviderResult:
        if self.should_fail:
            return NotificationProviderResult(
                success=False,
                failure_reason=self.fail_reason,
            )
        return NotificationProviderResult(
            success=True,
            provider_message_id=f"sms_msg_{notification.id}",
        )


class ProviderRegistry:
    def __init__(self):
        self._providers: Dict[str, NotificationProvider] = {}
        # Register default mock providers
        self.register(NotificationChannel.IN_APP.value, InAppNotificationProvider())
        self.register(NotificationChannel.EMAIL.value, EmailNotificationProvider())
        self.register(NotificationChannel.SMS.value, SmsNotificationProvider())

    def register(self, channel: str, provider: NotificationProvider) -> None:
        self._providers[channel] = provider

    def get(self, channel: str) -> NotificationProvider:
        provider = self._providers.get(channel)
        if not provider:
            # Fallback to InApp
            return self._providers.get(NotificationChannel.IN_APP.value, InAppNotificationProvider())
        return provider


# Global default registry instance
provider_registry = ProviderRegistry()
