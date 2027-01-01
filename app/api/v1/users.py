from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session
from app.core.cache import posts_cache
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import AppError
from app.models import User, UserRole
from app.schemas.auth import UserResponse

router = APIRouter(prefix="/api/v1/users", tags=["Users"])


class ProfileUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=120)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Rechaza nombres vacíos o formados solo por espacios."""
        if not v:
            raise ValueError("El nombre no puede estar vacío.")
        return v


@router.get("/me", response_model=UserResponse)
def get_my_profile(current_user: User = Depends(get_current_user)):
    """Devuelve el perfil del usuario autenticado."""
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_my_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Actualiza el nombre del perfil autenticado e invalida caché de posts."""
    if not payload.name:
        raise AppError(422, "VALIDATION_ERROR", "El nombre no puede estar vacío.")
    current_user.name = payload.name
    db.commit()
    db.refresh(current_user)
    posts_cache.invalidate_prefix("posts:")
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