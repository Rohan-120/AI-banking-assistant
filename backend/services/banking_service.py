from __future__ import annotations

import logging
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload

from backend.core.config import get_settings
from backend.models.account import Account
from backend.models.enums import AccountType, TransactionStatus, TransactionType
from backend.models.transaction import Transaction
from backend.models.user import User
from backend.schemas.account import AmountOperationRequest, TransferRequest
from backend.services.alert_service import AlertService
from backend.services.helpers import build_reference, normalize_currency


logger = logging.getLogger(__name__)


class BankingService:
    """Core banking workflows for account management and money movement."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.alert_service = AlertService()

    def list_accounts(self, db: Session, user: User) -> list[Account]:
        statement = (
            select(Account)
            .where(Account.user_id == user.id, Account.is_active.is_(True))
            .order_by(Account.created_at.asc())
        )
        return list(db.scalars(statement).all())

    def get_balance(self, db: Session, user: User, account_id: int | None) -> Account:
        return self._get_user_account(db, user, account_id)

    def deposit(self, db: Session, user: User, payload: AmountOperationRequest) -> tuple[Account, Transaction]:
        account = self._get_user_account(db, user, payload.account_id)
        self._ensure_account_allows_money_movement(account, action="Deposits")

        amount = normalize_currency(payload.amount)
        account.balance = normalize_currency(account.balance + amount)
        transaction = self._record_transaction(
            db=db,
            user_id=user.id,
            account=account,
            transaction_type=TransactionType.DEPOSIT,
            amount=amount,
            description=payload.description or "Cash deposit",
            reference_id=build_reference("DEP"),
        )
        db.commit()
        logger.info("Deposit completed for account %s | amount=%s", account.account_number, amount)
        return account, transaction

    def withdraw(self, db: Session, user: User, payload: AmountOperationRequest) -> tuple[Account, Transaction]:
        account = self._get_user_account(db, user, payload.account_id)
        self._ensure_account_allows_money_movement(account, action="Withdrawals")

        amount = normalize_currency(payload.amount)
        if account.balance < amount:
            self._record_transaction(
                db=db,
                user_id=user.id,
                account=account,
                transaction_type=TransactionType.WITHDRAWAL,
                amount=amount,
                description=payload.description or "Withdrawal rejected: insufficient balance",
                reference_id=build_reference("WDL"),
                status=TransactionStatus.FAILED,
            )
            db.commit()
            logger.warning(
                "Withdrawal blocked due to insufficient funds | account=%s | requested=%s | balance=%s",
                account.account_number,
                amount,
                account.balance,
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient balance. Overdrafts are not allowed.",
            )

        account.balance = normalize_currency(account.balance - amount)
        transaction = self._record_transaction(
            db=db,
            user_id=user.id,
            account=account,
            transaction_type=TransactionType.WITHDRAWAL,
            amount=amount,
            description=payload.description or "Cash withdrawal",
            reference_id=build_reference("WDL"),
        )
        db.commit()
        logger.info("Withdrawal completed for account %s | amount=%s", account.account_number, amount)
        return account, transaction

    def transfer(
        self,
        db: Session,
        user: User,
        payload: TransferRequest,
    ) -> tuple[Account, Account, Transaction, Transaction, str | None]:
        from_account = self._get_user_account(db, user, payload.from_account_id)
        self._ensure_account_allows_money_movement(from_account, action="Transfers")

        to_account = db.scalar(
            select(Account).where(
                Account.account_number == payload.to_account_number,
                Account.is_active.is_(True),
            )
        )
        if to_account is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Destination account not found.")
        if to_account.id == from_account.id:
            raise HTTPException(status_code=400, detail="Cannot transfer money to the same account.")
        if to_account.account_type == AccountType.FIXED_DEPOSIT:
            raise HTTPException(
                status_code=400,
                detail="Transfers into fixed deposit accounts are disabled in this project.",
            )

        amount = normalize_currency(payload.amount)
        if from_account.balance < amount:
            self._record_transaction(
                db=db,
                user_id=user.id,
                account=from_account,
                transaction_type=TransactionType.TRANSFER_OUT,
                amount=amount,
                description=payload.description or "Transfer rejected: insufficient balance",
                reference_id=build_reference("TRF"),
                status=TransactionStatus.FAILED,
            )
            db.commit()
            logger.warning(
                "Transfer blocked due to insufficient funds | from=%s | requested=%s | balance=%s",
                from_account.account_number,
                amount,
                from_account.balance,
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient balance. Overdrafts are not allowed.",
            )

        reference_id = build_reference("TRF")
        is_flagged = amount >= self.settings.fraud_alert_threshold
        flagged_reason = (
            f"Transfer crossed the INR {self.settings.fraud_alert_threshold} alert threshold."
            if is_flagged
            else None
        )

        from_account.balance = normalize_currency(from_account.balance - amount)
        to_account.balance = normalize_currency(to_account.balance + amount)

        outgoing_transaction = self._record_transaction(
            db=db,
            user_id=user.id,
            account=from_account,
            related_account=to_account,
            transaction_type=TransactionType.TRANSFER_OUT,
            amount=amount,
            description=payload.description or f"Transfer to {to_account.account_number}",
            reference_id=reference_id,
            is_flagged=is_flagged,
            flagged_reason=flagged_reason,
        )
        incoming_transaction = self._record_transaction(
            db=db,
            user_id=to_account.user_id,
            account=to_account,
            related_account=from_account,
            transaction_type=TransactionType.TRANSFER_IN,
            amount=amount,
            description=payload.description or f"Transfer from {from_account.account_number}",
            reference_id=reference_id,
            is_flagged=is_flagged,
            flagged_reason=flagged_reason,
        )

        db.commit()
        alert_message = None
        if is_flagged:
            alert_message = self.alert_service.send_large_transfer_alert(
                user=user,
                account=from_account,
                amount=amount,
                reference_id=reference_id,
            )

        logger.info(
            "Transfer completed | from=%s | to=%s | amount=%s | flagged=%s",
            from_account.account_number,
            to_account.account_number,
            amount,
            is_flagged,
        )
        return from_account, to_account, outgoing_transaction, incoming_transaction, alert_message

    def get_transactions(
        self,
        db: Session,
        user: User,
        account_id: int | None = None,
        limit: int = 20,
    ) -> list[Transaction]:
        statement = (
            select(Transaction)
            .options(selectinload(Transaction.account), selectinload(Transaction.related_account))
            .where(Transaction.user_id == user.id)
            .order_by(desc(Transaction.created_at))
            .limit(limit)
        )
        if account_id is not None:
            statement = statement.where(Transaction.account_id == account_id)
        return list(db.scalars(statement).all())

    def _get_user_account(self, db: Session, user: User, account_id: int | None) -> Account:
        statement = select(Account).where(Account.user_id == user.id, Account.is_active.is_(True))
        if account_id is not None:
            statement = statement.where(Account.id == account_id)
        else:
            statement = statement.order_by(Account.created_at.asc())

        account = db.scalar(statement)
        if account is None:
            detail = "No active account found for this user." if account_id is None else "Account not found."
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
        return account

    def _ensure_account_allows_money_movement(self, account: Account, action: str) -> None:
        if account.account_type == AccountType.FIXED_DEPOSIT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{action} are not allowed for fixed deposit accounts in this project.",
            )

    def _record_transaction(
        self,
        db: Session,
        user_id: int,
        account: Account,
        transaction_type: TransactionType,
        amount: Decimal,
        description: str,
        reference_id: str,
        status: TransactionStatus = TransactionStatus.SUCCESS,
        related_account: Account | None = None,
        is_flagged: bool = False,
        flagged_reason: str | None = None,
    ) -> Transaction:
        transaction = Transaction(
            user_id=user_id,
            account_id=account.id,
            account=account,
            related_account_id=related_account.id if related_account else None,
            related_account=related_account,
            transaction_type=transaction_type,
            status=status,
            amount=amount,
            description=description,
            reference_id=reference_id,
            is_flagged=is_flagged,
            flagged_reason=flagged_reason,
        )
        db.add(transaction)
        db.flush()
        logger.info(
            "Transaction logged | type=%s | account=%s | amount=%s | status=%s | reference=%s",
            transaction_type,
            account.account_number,
            amount,
            status,
            reference_id,
        )
        return transaction
