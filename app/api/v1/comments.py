from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import AppError
from app.models import Comment, User, UserRole
from app.schemas.blog import CommentResponse, CommentUpdate

router = APIRouter(prefix="/api/v1/comments", tags=["Comments"])


@router.put("/{comment_id}", response_model=CommentResponse)
def update_comment_direct(
    comment_id: int,
    payload: CommentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Edita un comentario por su ID si es el dueño o admin."""
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not comment:
        raise AppError(404, "COMMENT_NOT_FOUND", "Comentario no encontrado.")

    if current_user.role != UserRole.admin and comment.user_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Solo puedes editar tus propios comentarios.")

    comment.content = payload.content
    db.commit()
    db.refresh(comment)
    return comment


@router.delete("/{comment_id}", status_code=204)
def delete_comment_direct(
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Elimina un comentario por su ID si es el dueño o admin."""
    comment = db.query(Comment).filter(Comment.id == comment_id).first()
    if not comment:
        raise AppError(404, "COMMENT_NOT_FOUND", "Comentario no encontrado.")

    if current_user.role != UserRole.admin and comment.user_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Solo puedes eliminar tus propios comentarios.")

    db.delete(comment)
    db.commit()