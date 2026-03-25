from __future__ import annotations

import logging
from decimal import Decimal

from backend.core.config import get_settings
from backend.models.account import Account
from backend.models.user import User


logger = logging.getLogger(__name__)


class AlertService:
    """Placeholder notification service for fraud, SMS, and email alerts."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def send_large_transfer_alert(
        self,
        user: User,
        account: Account,
        amount: Decimal,
        reference_id: str,
    ) -> str:
        message = (
            f"Large transfer alert for {user.email}. "
            f"Account {account.account_number} initiated a transfer of INR {amount} "
            f"with reference {reference_id}."
        )
        logger.warning(message)
        self.send_email_alert(user.email, "Large transfer alert", message)
        if user.phone_number:
            self.send_sms_alert(user.phone_number, message)
        return "Large transfer detected. Fraud alert has been logged for review."

    def send_email_alert(self, email: str, subject: str, body: str) -> None:
        if self.settings.email_alerts_enabled:
            logger.info("Email alert sent to %s | %s | %s", email, subject, body)
            return
        logger.info("Email alert placeholder for %s | %s | %s", email, subject, body)

    def send_sms_alert(self, phone_number: str, body: str) -> None:
        if self.settings.sms_alerts_enabled:
            logger.info("SMS alert sent to %s | %s", phone_number, body)
            return
        logger.info("SMS alert placeholder for %s | %s", phone_number, body)
