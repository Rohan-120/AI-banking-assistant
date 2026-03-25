from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.auth.dependencies import get_current_user
from backend.database.session import get_db
from backend.models.user import User
from backend.schemas.account import (
    AccountResponse,
    AmountOperationRequest,
    BalanceResponse,
    OperationResponse,
    TransferRequest,
    TransferResponse,
)
from backend.schemas.transaction import TransactionHistoryResponse
from backend.services.banking_service import BankingService


router = APIRouter(tags=["Banking"])
banking_service = BankingService()


@router.get("/accounts", response_model=list[AccountResponse])
def list_accounts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AccountResponse]:
    return banking_service.list_accounts(db, current_user)


@router.get("/balance", response_model=BalanceResponse)
def get_balance(
    account_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BalanceResponse:
    account = banking_service.get_balance(db, current_user, account_id)
    return BalanceResponse(message="Balance fetched successfully.", account=account)


@router.post("/deposit", response_model=OperationResponse)
def deposit(
    payload: AmountOperationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OperationResponse:
    account, transaction = banking_service.deposit(db, current_user, payload)
    return OperationResponse(
        message="Deposit completed successfully.",
        account=account,
        transaction=transaction,
    )


@router.post("/withdraw", response_model=OperationResponse)
def withdraw(
    payload: AmountOperationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OperationResponse:
    account, transaction = banking_service.withdraw(db, current_user, payload)
    return OperationResponse(
        message="Withdrawal completed successfully.",
        account=account,
        transaction=transaction,
    )


@router.post("/transfer", response_model=TransferResponse)
def transfer(
    payload: TransferRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransferResponse:
    debited_account, credited_account, outgoing_transaction, incoming_transaction, alert = (
        banking_service.transfer(db, current_user, payload)
    )
    return TransferResponse(
        message="Transfer completed successfully.",
        debited_account=debited_account,
        credited_account_number=credited_account.account_number,
        outgoing_transaction=outgoing_transaction,
        incoming_transaction=incoming_transaction,
        alert=alert,
    )


@router.get("/transactions", response_model=TransactionHistoryResponse)
def list_transactions(
    account_id: int | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TransactionHistoryResponse:
    items = banking_service.get_transactions(db, current_user, account_id=account_id, limit=limit)
    return TransactionHistoryResponse(count=len(items), items=items)
