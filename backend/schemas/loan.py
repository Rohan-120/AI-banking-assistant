from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from backend.models.enums import LoanStatus


class LoanEligibilityRequest(BaseModel):
    account_id: int
    amount: Decimal = Field(gt=0)
    tenure_months: int = Field(ge=6, le=84)


class LoanEligibilityResponse(BaseModel):
    eligible: bool
    message: str
    requested_amount: Decimal
    max_eligible_amount: Decimal
    interest_rate: Decimal | None = None
    estimated_monthly_installment: Decimal | None = None


class LoanApplicationRequest(LoanEligibilityRequest):
    loan_type: str = Field(default="Personal Loan", min_length=3, max_length=50)
    purpose: str = Field(default="General banking purpose", min_length=3, max_length=255)


class LoanResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    account_id: int
    account_number: str | None = None
    loan_type: str
    amount: Decimal
    tenure_months: int
    interest_rate: Decimal | None = None
    monthly_installment: Decimal | None = None
    status: LoanStatus
    purpose: str
    eligibility_message: str
    created_at: datetime


class LoanApplicationResponse(BaseModel):
    message: str
    eligibility: LoanEligibilityResponse
    loan: LoanResponse
