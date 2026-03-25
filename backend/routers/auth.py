from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.schemas.auth import AuthResponse, LoginRequest, RegisterRequest
from backend.services.auth_service import AuthService


router = APIRouter(tags=["Authentication"])
auth_service = AuthService()


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user, accounts, access_token = auth_service.register_user(db, payload)
    return AuthResponse(
        message="User registered successfully.",
        access_token=access_token,
        user=user,
        accounts=accounts,
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user, accounts, access_token = auth_service.login_user(db, payload)
    return AuthResponse(
        message="Login successful.",
        access_token=access_token,
        user=user,
        accounts=accounts,
    )
