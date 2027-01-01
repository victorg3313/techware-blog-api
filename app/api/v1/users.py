from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import AppError
from app.models import User, UserRole
from app.schemas.auth import UserResponse

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    """Devuelve el perfil del usuario autenticado."""
    return current_user


@router.get("/{user_id}", response_model=UserResponse)
def get_user_profile(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Devuelve el perfil de un usuario por su ID."""
    if current_user.role != UserRole.admin and current_user.id != user_id:
        raise AppError(403, "FORBIDDEN", "No puedes ver este perfil.")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise AppError(404, "USER_NOT_FOUND", "Usuario no encontrado.")
    return user