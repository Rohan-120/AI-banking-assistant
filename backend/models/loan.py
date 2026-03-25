from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database.base import Base
from backend.models.enums import LoanStatus

if TYPE_CHECKING:
    from backend.models.account import Account
    from backend.models.user import User


class Loan(Base):
    __tablename__ = "loans"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False, index=True)
    loan_type: Mapped[str] = mapped_column(String(50), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    tenure_months: Mapped[int] = mapped_column(nullable=False)
    interest_rate: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    monthly_installment: Mapped[Decimal | None] = mapped_column(Numeric(15, 2), nullable=True)
    status: Mapped[LoanStatus] = mapped_column(Enum(LoanStatus), nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility_message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="loans")
    account: Mapped["Account"] = relationship()

    @property
    def account_number(self) -> str | None:
        return self.account.account_number if self.account else None
