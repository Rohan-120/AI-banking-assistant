from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from backend.models.enums import TransactionStatus, TransactionType


class TransactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    account_id: int
    account_number: str | None = None
    related_account_id: int | None = None
    related_account_number: str | None = None
    transaction_type: TransactionType
    status: TransactionStatus
    amount: Decimal
    description: str | None = None
    reference_id: str
    is_flagged: bool
    flagged_reason: str | None = None
    created_at: datetime


class TransactionHistoryResponse(BaseModel):
    count: int
    items: list[TransactionResponse]
