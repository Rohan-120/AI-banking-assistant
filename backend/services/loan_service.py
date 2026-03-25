from __future__ import annotations

import logging
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.account import Account
from backend.models.enums import AccountType, LoanStatus, TransactionStatus, TransactionType
from backend.models.loan import Loan
from backend.models.transaction import Transaction
from backend.models.user import User
from backend.schemas.loan import LoanApplicationRequest, LoanEligibilityResponse
from backend.services.helpers import build_reference, normalize_currency


logger = logging.getLogger(__name__)


class LoanService:
    """Loan eligibility checks and application processing."""

    minimum_loan_amount = Decimal("10000.00")
    maximum_loan_amount = Decimal("500000.00")
    minimum_balance_for_loan = Decimal("2000.00")
    eligibility_multiplier = Decimal("5.00")

    def check_eligibility(
        self,
        db: Session,
        user: User,
        account_id: int,
        amount: Decimal,
        tenure_months: int,
    ) -> LoanEligibilityResponse:
        account = self._get_user_account(db, user, account_id)
        amount = normalize_currency(amount)
        return self._evaluate(account, amount, tenure_months)

    def apply(
        self,
        db: Session,
        user: User,
        payload: LoanApplicationRequest,
    ) -> tuple[str, LoanEligibilityResponse, Loan]:
        account = self._get_user_account(db, user, payload.account_id)
        amount = normalize_currency(payload.amount)
        eligibility = self._evaluate(account, amount, payload.tenure_months)
        loan_status = LoanStatus.APPROVED if eligibility.eligible else LoanStatus.REJECTED

        loan = Loan(
            user_id=user.id,
            account_id=account.id,
            account=account,
            loan_type=payload.loan_type,
            amount=amount,
            tenure_months=payload.tenure_months,
            interest_rate=eligibility.interest_rate,
            monthly_installment=eligibility.estimated_monthly_installment,
            status=loan_status,
            purpose=payload.purpose,
            eligibility_message=eligibility.message,
        )
        db.add(loan)
        db.flush()

        db.add(
            Transaction(
                user_id=user.id,
                account_id=account.id,
                account=account,
                transaction_type=TransactionType.LOAN_APPLICATION,
                status=TransactionStatus.SUCCESS if eligibility.eligible else TransactionStatus.FAILED,
                amount=amount,
                description=f"Loan application created for {payload.loan_type}.",
                reference_id=build_reference("LAP"),
            )
        )

        if eligibility.eligible:
            account.balance = normalize_currency(account.balance + amount)
            db.add(
                Transaction(
                    user_id=user.id,
                    account_id=account.id,
                    account=account,
                    transaction_type=TransactionType.LOAN_DISBURSEMENT,
                    status=TransactionStatus.SUCCESS,
                    amount=amount,
                    description=f"{payload.loan_type} approved and credited to account.",
                    reference_id=build_reference("LDS"),
                )
            )
            message = "Loan approved and credited to the selected account."
        else:
            message = "Loan application rejected based on the current eligibility rules."

        db.commit()
        logger.info(
            "Loan processed | user=%s | account=%s | amount=%s | status=%s",
            user.email,
            account.account_number,
            amount,
            loan_status,
        )
        return message, eligibility, loan

    def _get_user_account(self, db: Session, user: User, account_id: int) -> Account:
        account = db.scalar(
            select(Account).where(
                Account.id == account_id,
                Account.user_id == user.id,
                Account.is_active.is_(True),
            )
        )
        if account is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found.")
        return account

    def _evaluate(self, account: Account, amount: Decimal, tenure_months: int) -> LoanEligibilityResponse:
        max_eligible_amount = normalize_currency(
            min(account.balance * self.eligibility_multiplier, self.maximum_loan_amount)
        )

        if account.account_type == AccountType.FIXED_DEPOSIT:
            return LoanEligibilityResponse(
                eligible=False,
                message="Loan requests are only supported for savings and current accounts in this project.",
                requested_amount=amount,
                max_eligible_amount=max_eligible_amount,
            )
        if amount < self.minimum_loan_amount:
            return LoanEligibilityResponse(
                eligible=False,
                message=f"Minimum loan amount is INR {self.minimum_loan_amount}.",
                requested_amount=amount,
                max_eligible_amount=max_eligible_amount,
            )
        if account.balance < self.minimum_balance_for_loan:
            return LoanEligibilityResponse(
                eligible=False,
                message=(
                    f"Maintain at least INR {self.minimum_balance_for_loan} "
                    "to become eligible for a loan request."
                ),
                requested_amount=amount,
                max_eligible_amount=max_eligible_amount,
            )
        if amount > self.maximum_loan_amount:
            return LoanEligibilityResponse(
                eligible=False,
                message=f"Maximum loan amount is INR {self.maximum_loan_amount}.",
                requested_amount=amount,
                max_eligible_amount=max_eligible_amount,
            )
        if amount > max_eligible_amount:
            return LoanEligibilityResponse(
                eligible=False,
                message=(
                    "Requested amount exceeds the account-based eligibility cap. "
                    f"Current maximum eligible amount is INR {max_eligible_amount}."
                ),
                requested_amount=amount,
                max_eligible_amount=max_eligible_amount,
            )

        interest_rate = self._calculate_interest_rate(amount, tenure_months)
        emi = self._calculate_emi(amount, interest_rate, tenure_months)
        return LoanEligibilityResponse(
            eligible=True,
            message="Loan request is eligible based on current balance, tenure, and account rules.",
            requested_amount=amount,
            max_eligible_amount=max_eligible_amount,
            interest_rate=interest_rate,
            estimated_monthly_installment=emi,
        )

    def _calculate_interest_rate(self, amount: Decimal, tenure_months: int) -> Decimal:
        rate = Decimal("10.50")
        if amount > Decimal("200000.00"):
            rate += Decimal("1.50")
        if tenure_months > 36:
            rate += Decimal("0.50")
        return normalize_currency(rate)

    def _calculate_emi(self, principal: Decimal, annual_interest_rate: Decimal, tenure_months: int) -> Decimal:
        monthly_rate = float(annual_interest_rate) / 1200
        principal_value = float(principal)
        if monthly_rate == 0:
            return normalize_currency(Decimal(principal_value / tenure_months))
        growth_factor = (1 + monthly_rate) ** tenure_months
        emi = principal_value * monthly_rate * growth_factor / (growth_factor - 1)
        return normalize_currency(Decimal(str(emi)))
