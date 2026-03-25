from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.auth.dependencies import get_current_user
from backend.database.session import get_db
from backend.models.user import User
from backend.schemas.loan import (
    LoanApplicationRequest,
    LoanApplicationResponse,
    LoanEligibilityRequest,
    LoanEligibilityResponse,
)
from backend.services.loan_service import LoanService


router = APIRouter(tags=["Loans"])
loan_service = LoanService()


@router.post("/loan/eligibility", response_model=LoanEligibilityResponse)
def check_loan_eligibility(
    payload: LoanEligibilityRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LoanEligibilityResponse:
    return loan_service.check_eligibility(
        db=db,
        user=current_user,
        account_id=payload.account_id,
        amount=payload.amount,
        tenure_months=payload.tenure_months,
    )


@router.post("/loan/apply", response_model=LoanApplicationResponse)
def apply_for_loan(
    payload: LoanApplicationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LoanApplicationResponse:
    message, eligibility, loan = loan_service.apply(db=db, user=current_user, payload=payload)
    return LoanApplicationResponse(message=message, eligibility=eligibility, loan=loan)
