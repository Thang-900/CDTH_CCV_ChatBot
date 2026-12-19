from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from database.session import get_db
from models.game_models import User, UserCaseSession
from security.auth import AuthenticationError, decode_access_token
from services.interrogation_service import InterrogationService

bearer_scheme = HTTPBearer(auto_error=False)


def get_interrogation_service(
    db: Session = Depends(get_db),
) -> InterrogationService:
    return InterrogationService(db)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer access token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        user_id = decode_access_token(credentials.credentials)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with access token no longer exists",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_permission(permission_code: str) -> Callable:
    def permission_dependency(
        user: User = Depends(get_current_user),
    ) -> User:
        granted = {
            permission.code
            for role in user.roles
            for permission in role.permissions
        }
        if permission_code not in granted:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permission",
            )
        return user

    return permission_dependency


def require_session_owner(
    db: Session,
    session_id: str,
    user_id: str,
) -> None:
    session = db.get(UserCaseSession, session_id)
    if session is None or session.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found",
        )