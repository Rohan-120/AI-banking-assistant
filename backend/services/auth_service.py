from __future__ import annotations

import logging
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.auth.security import create_access_token, get_password_hash, verify_password
from backend.models.account import Account
from backend.models.enums import TransactionStatus, TransactionType
from backend.models.transaction import Transaction
from backend.models.user import User
from backend.schemas.auth import LoginRequest, RegisterRequest
from backend.services.helpers import build_reference, generate_account_number, normalize_currency


logger = logging.getLogger(__name__)


class AuthService:
    """Handle authentication and user onboarding workflows."""

    def register_user(self, db: Session, payload: RegisterRequest) -> tuple[User, list[Account], str]:
        normalized_email = payload.email.lower()
        existing_user = db.scalar(select(User).where(User.email == normalized_email))
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A user with this email already exists.",
            )

        initial_deposit = normalize_currency(Decimal(payload.initial_deposit))
        user = User(
            full_name=payload.full_name.strip(),
            email=normalized_email,
            phone_number=payload.phone_number,
            password_hash=get_password_hash(payload.password),
        )
        db.add(user)
        db.flush()

        account = Account(
            user_id=user.id,
            account_number=self._generate_unique_account_number(db),
            account_type=payload.account_type,
            balance=initial_deposit,
        )
        db.add(account)
        db.flush()

        if initial_deposit > 0:
            db.add(
                Transaction(
                    user_id=user.id,
                    account_id=account.id,
                    account=account,
                    transaction_type=TransactionType.DEPOSIT,
                    status=TransactionStatus.SUCCESS,
                    amount=initial_deposit,
                    description="Opening balance credited during registration.",
                    reference_id=build_reference("OPN"),
                )
            )

        db.commit()

        user = db.scalar(
            select(User)
            .options(selectinload(User.accounts))
            .where(User.id == user.id)
        )
        if user is None:
            raise HTTPException(status_code=500, detail="Unable to load registered user.")

        access_token = create_access_token(user.id)
        logger.info("New user registered: %s", user.email)
        return user, list(user.accounts), access_token

    def login_user(self, db: Session, payload: LoginRequest) -> tuple[User, list[Account], str]:
        user = db.scalar(
            select(User)
            .options(selectinload(User.accounts))
            .where(User.email == payload.email.lower())
        )
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
            )

        access_token = create_access_token(user.id)
        logger.info("User logged in: %s", user.email)
        return user, list(user.accounts), access_token

    def _generate_unique_account_number(self, db: Session) -> str:
        for _ in range(20):
            candidate = generate_account_number()
            exists = db.scalar(select(Account).where(Account.account_number == candidate))
            if exists is None:
                return candidate
        raise HTTPException(status_code=500, detail="Unable to generate a unique account number.")
