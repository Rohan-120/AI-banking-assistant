from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from backend.models.enums import AccountType
from backend.schemas.transaction import TransactionResponse


class AccountResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_number: str
    account_type: AccountType
    balance: Decimal
    currency: str
    is_active: bool
    created_at: datetime


class BalanceResponse(BaseModel):
    message: str
    account: AccountResponse


class AmountOperationRequest(BaseModel):
    account_id: int
    amount: Decimal = Field(gt=0)
    description: str | None = Field(default=None, max_length=255)


class TransferRequest(BaseModel):
    from_account_id: int
    to_account_number: str = Field(min_length=8, max_length=20)
    amount: Decimal = Field(gt=0)
    description: str | None = Field(default="Peer transfer", max_length=255)


class OperationResponse(BaseModel):
    message: str
    account: AccountResponse
    transaction: TransactionResponse


class TransferResponse(BaseModel):
    message: str
    debited_account: AccountResponse
    credited_account_number: str
    outgoing_transaction: TransactionResponse
    incoming_transaction: TransactionResponse
    alert: str | None = None
