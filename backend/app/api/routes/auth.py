"""Autenticación: login que emite un JWT (prototipo de tesis con usuario demo)."""

from __future__ import annotations

import secrets

from fastapi import APIRouter, HTTPException, status

from app.config import get_settings
from app.core.security import create_access_token
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest) -> TokenResponse:
    settings = get_settings()
    user_ok = secrets.compare_digest(payload.username, settings.demo_username)
    pwd_ok = secrets.compare_digest(payload.password, settings.demo_password)
    # & evita short-circuit
    if not (user_ok & pwd_ok):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas",
        )
    token = create_access_token(subject=payload.username)
    return TokenResponse(access_token=token)
