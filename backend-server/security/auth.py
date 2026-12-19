from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.game_models import Role, User
from schemas.auth import AuthTokenResponse, AuthUser, LoginRequest, RegisterRequest

password_hash = PasswordHash.recommended()


class AuthenticationError(Exception):
    pass


def _secret_key() -> str:
    secret = os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("JWT_SECRET_KEY must be configured")
    if len(secret.encode("utf-8")) < 32:
        raise RuntimeError("JWT_SECRET_KEY must be at least 32 bytes")
    return secret


def _token_expiration() -> datetime:
    minutes = int(os.getenv("JWT_ACCESS_TOKEN_MINUTES", "60"))
    if minutes <= 0:
        raise RuntimeError("JWT_ACCESS_TOKEN_MINUTES must be greater than zero")
    return datetime.now(timezone.utc) + timedelta(minutes=minutes)


def create_access_token(user: User) -> str:
    return jwt.encode(
        {"sub": user.id, "exp": _token_expiration()},
        _secret_key(),
        algorithm="HS256",
    )


def decode_access_token(token: str) -> str:
    try:
        payload = jwt.decode(token, _secret_key(), algorithms=["HS256"])
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid or expired access token") from exc

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise AuthenticationError("Invalid access token subject")
    return subject


def _auth_response(user: User) -> AuthTokenResponse:
    return AuthTokenResponse(
        access_token=create_access_token(user),
        user=AuthUser(
            id=user.id,
            username=user.username or "",
            roles=sorted(role.name for role in user.roles),
        ),
    )


def register_user(db: Session, request: RegisterRequest) -> AuthTokenResponse:
    existing_stmt = select(User).where(User.username == request.username)
    if request.email:
        existing_stmt = select(User).where(
            (User.username == request.username) | (User.email == request.email)
        )
    existing = db.scalar(existing_stmt)
    if existing is not None:
        raise ValueError("Username or email is already registered")

    player_role = db.scalar(select(Role).where(Role.name == "player"))
    if player_role is None:
        raise RuntimeError("RBAC roles are missing; run database migrations first")

    user = User(
        id=uuid4().hex,
        username=request.username,
        email=request.email,
        display_name=request.display_name,
        password_hash=password_hash.hash(request.password),
        roles=[player_role],
    )
    try:
        db.add(user)
        db.flush()
        response = _auth_response(user)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("Username or email is already registered") from exc
    return response


def authenticate_user(db: Session, request: LoginRequest) -> AuthTokenResponse:
    user = db.scalar(select(User).where(User.username == request.username))
    if (
        user is None
        or user.password_hash is None
        or not password_hash.verify(request.password, user.password_hash)
    ):
        raise AuthenticationError("Incorrect username or password")
    return _auth_response(user)
