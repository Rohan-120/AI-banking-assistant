from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from backend.models.enums import AccountType
from backend.schemas.account import AccountResponse


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=3, max_length=100)
    email: EmailStr
    phone_number: str | None = Field(default=None, max_length=20)
    password: str = Field(min_length=8, max_length=128)
    account_type: AccountType = AccountType.SAVINGS
    initial_deposit: Decimal = Field(default=Decimal("0.00"), ge=0)

    @field_validator("full_name", mode="before")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return value.strip()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: EmailStr
    phone_number: str | None
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    message: str
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    accounts: list[AccountResponse]
