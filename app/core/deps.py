from typing import Callable
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
import jwt
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.security import decode_access_token
from app.models import User, UserRole

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise AppError(401, "UNAUTHORIZED", "Token Bearer requerido.")

    token = credentials.credentials.strip()
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", ""))
    except (jwt.PyJWTError, ValueError):
        raise AppError(401, "UNAUTHORIZED", "Token inválido o expirado.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AppError(401, "UNAUTHORIZED", "Usuario no encontrado.")
    return user


def require_role(*allowed_roles: UserRole) -> Callable:
    def _role_guard(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise AppError(403, "FORBIDDEN", "No tienes permisos para realizar esta acción.")
        return current_user

    return _role_guard