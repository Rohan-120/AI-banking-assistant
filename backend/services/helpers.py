from __future__ import annotations

import secrets
import string
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4


TWO_PLACES = Decimal("0.01")


def normalize_currency(amount: Decimal) -> Decimal:
    return amount.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def build_reference(prefix: str) -> str:
    return f"{prefix}-{uuid4().hex[:10].upper()}"


def generate_account_number() -> str:
    return "".join(secrets.choice(string.digits) for _ in range(12))
