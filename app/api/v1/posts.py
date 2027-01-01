import math
from typing import Optional
from fastapi import APIRouter, Depends, Query, Request
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import or_
from sqlalchemy.orm import Session
import jwt
from app.core.cache import posts_cache
from app.core.database import get_db
from app.core.deps import bearer_scheme, get_current_user, require_role
from app.core.exceptions import AppError
from app.core.limiter import limiter
from app.core.security import decode_access_token
from app.models import Category, Comment, Post, PostStatus, Tag, User, UserRole
from app.schemas.blog import (
    CommentCreate,
    CommentResponse,
    CommentUpdate,
    PaginatedPostsResponse,
    PostCreate,
    PostResponse,
    PostUpdate,
)
from app.utils.slug import slugify

router = APIRouter(prefix="/api/v1/posts", tags=["Posts & Comments"])


def _get_optional_user(
    credentials: HTTPAuthorizationCredentials | None, db: Session
) -> Optional[User]:
    if not credentials or credentials.scheme.lower() != "bearer":
        return None
    token = credentials.credentials.strip()
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", ""))
    except (jwt.PyJWTError, ValueError):
        return None
    return db.query(User).filter(User.id == user_id).first()


def _can_access_post(post: Post, current_user: Optional[User]) -> bool:
    if post.status == PostStatus.published:
        return True
    if current_user is None:
        return False
    return current_user.role == UserRole.admin or post.author_id == current_user.id


def _unique_slug(base_title: str, db: Session, exclude_post_id: Optional[int] = None) -> str:
    base_slug = slugify(base_title)
    candidate = base_slug
    counter = 2
    while True:
        q = db.query(Post).filter(Post.slug == candidate)
        if exclude_post_id is not None:
            q = q.filter(Post.id != exclude_post_id)
        if not q.first():
            return candidate
        candidate = f"{base_slug}-{counter}"
        counter += 1


@router.get("", response_model=PaginatedPostsResponse)
def list_posts(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=10, ge=1, le=50),
    q: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    tag: Optional[str] = Query(default=None),
    status: Optional[PostStatus] = Query(default=None),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """Lista artículos con paginación, búsqueda y filtros; aplica caché para público y rol user."""
    current_user = _get_optional_user(credentials, db)
    is_public_or_user = current_user is None or current_user.role == UserRole.user

    cache_key = (
        f"posts:list:p={page}:l={limit}:q={q}:c={category}:t={tag}:s={status}:pub={is_public_or_user}"
    )
    if is_public_or_user and (status is None or status == PostStatus.published):
        cached = posts_cache.get(cache_key)
        if cached is not None:
            return cached

    query = db.query(Post)

    # Control estricto de visibilidad de borradores
    if is_public_or_user:
        if status == PostStatus.draft:
            return PaginatedPostsResponse(items=[], page=page, limit=limit, total=0, totalPages=1)
        query = query.filter(Post.status == PostStatus.published)
    elif current_user.role == UserRole.author:
        # Un author solo ve publicados + SUS propios borradores
        if status == PostStatus.draft:
            query = query.filter(Post.status == PostStatus.draft, Post.author_id == current_user.id)
        elif status == PostStatus.published:
            query = query.filter(Post.status == PostStatus.published)
        else:
            query = query.filter(
                or_(Post.status == PostStatus.published, Post.author_id == current_user.id)
            )
    else:
        # Admin puede ver todos y filtrar por status libremente
        if status is not None:
            query = query.filter(Post.status == status)

    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter((Post.title.ilike(pattern)) | (Post.content.ilike(pattern)))

    if category:
        query = query.join(Category).filter(Category.slug == category.strip().lower())

    if tag:
        query = query.join(Post.tags).filter(Tag.slug == tag.strip().lower())

    total = query.count()
    total_pages = max(1, math.ceil(total / limit))
    items = (
        query.order_by(Post.created_at.desc())
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    response = PaginatedPostsResponse(
        items=[PostResponse.model_validate(p) for p in items],
        page=page,
        limit=limit,
        total=total,
        totalPages=total_pages,
    )

    if is_public_or_user and (status is None or status == PostStatus.published):
        posts_cache.set(cache_key, response)

    return response


@router.get("/{id_or_slug}", response_model=PostResponse)
def get_post(
    id_or_slug: str,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """Obtiene un artículo por ID o slug; protege borradores devolviendo 404 si no es dueño/admin."""
    current_user = _get_optional_user(credentials, db)
    is_slug = not id_or_slug.isdigit()
    cache_key = f"posts:detail:{id_or_slug.strip().lower()}"

    if is_slug and (current_user is None or current_user.role == UserRole.user):
        cached = posts_cache.get(cache_key)
        if cached is not None:
            return cached

    if not is_slug:
        post = db.query(Post).filter(Post.id == int(id_or_slug)).first()
    else:
        post = db.query(Post).filter(Post.slug == id_or_slug.strip().lower()).first()

    if not post or not _can_access_post(post, current_user):
        raise AppError(404, "POST_NOT_FOUND", "Artículo no encontrado.")

    response = PostResponse.model_validate(post)
    if is_slug and post.status == PostStatus.published:
        posts_cache.set(cache_key, response)

    return response


@router.post("", response_model=PostResponse, status_code=201)
def create_post(
    payload: PostCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.author, UserRole.admin)),
):
    if payload.category_id is not None:
        cat = db.query(Category).filter(Category.id == payload.category_id).first()
        if not cat:
            raise AppError(400, "INVALID_CATEGORY", "La categoría indicada no existe.")

    tags = []
    if payload.tag_ids:
        tags = db.query(Tag).filter(Tag.id.in_(payload.tag_ids)).all()

    post = Post(
        title=payload.title.strip(),
        slug=_unique_slug(payload.title, db),
        content=payload.content,
        status=payload.status,
        author_id=current_user.id,
        category_id=payload.category_id,
        tags=tags,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    posts_cache.invalidate_prefix("posts:")
    return post


@router.put("/{post_id}", response_model=PostResponse)
def update_post(
    post_id: int,
    payload: PostUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.author, UserRole.admin)),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise AppError(404, "POST_NOT_FOUND", "Artículo no encontrado.")

    if current_user.role != UserRole.admin and post.author_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Solo puedes editar tus propios artículos.")

    if payload.title is not None:
        post.title = payload.title.strip()
        post.slug = _unique_slug(payload.title, db, exclude_post_id=post.id)
    if payload.content is not None:
        post.content = payload.content
    if payload.status is not None:
        post.status = payload.status
    if payload.category_id is not None:
        cat = db.query(Category).filter(Category.id == payload.category_id).first()
        if not cat:
            raise AppError(400, "INVALID_CATEGORY", "La categoría indicada no existe.")
        post.category_id = payload.category_id
    if payload.tag_ids is not None:
        post.tags = db.query(Tag).filter(Tag.id.in_(payload.tag_ids)).all()

    db.commit()
    db.refresh(post)
    posts_cache.invalidate_prefix("posts:")
    return post


@router.delete("/{post_id}", status_code=204)
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.author, UserRole.admin)),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        raise AppError(404, "POST_NOT_FOUND", "Artículo no encontrado.")

    if current_user.role != UserRole.admin and post.author_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Solo puedes eliminar tus propios artículos.")

    db.delete(post)
    db.commit()
    posts_cache.invalidate_prefix("posts:")


@router.get("/{post_id}/comments", response_model=list[CommentResponse])
def list_comments(
    post_id: int,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """Lista los comentarios de un artículo protegiendo el acceso a borradores."""
    post = db.query(Post).filter(Post.id == post_id).first()
    current_user = _get_optional_user(credentials, db)
    if not post or not _can_access_post(post, current_user):
        raise AppError(404, "POST_NOT_FOUND", "Artículo no encontrado.")
    return db.query(Comment).filter(Comment.post_id == post_id).order_by(Comment.created_at.asc()).all()


@router.post("/{post_id}/comments", response_model=CommentResponse, status_code=201)
@limiter.limit("10/minute")
def create_comment(
    request: Request,
    post_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Crea un comentario autenticado con límite de 10 peticiones por minuto por IP."""
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post or not _can_access_post(post, current_user):
        raise AppError(404, "POST_NOT_FOUND", "Artículo no encontrado.")

    comment = Comment(
        content=payload.content,
        post_id=post_id,
        user_id=current_user.id,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.put("/{post_id}/comments/{comment_id}", response_model=CommentResponse)
def update_comment(
    post_id: int,
    comment_id: int,
    payload: CommentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comment = (
        db.query(Comment)
        .filter(Comment.id == comment_id, Comment.post_id == post_id)
        .first()
    )
    if not comment:
        raise AppError(404, "COMMENT_NOT_FOUND", "Comentario no encontrado.")

    if current_user.role != UserRole.admin and comment.user_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Solo puedes editar tus propios comentarios.")

    comment.content = payload.content
    db.commit()
    db.refresh(comment)
    return comment


@router.delete("/{post_id}/comments/{comment_id}", status_code=204)
def delete_comment(
    post_id: int,
    comment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    comment = (
        db.query(Comment)
        .filter(Comment.id == comment_id, Comment.post_id == post_id)
        .first()
    )
    if not comment:
        raise AppError(404, "COMMENT_NOT_FOUND", "Comentario no encontrado.")

    if current_user.role != UserRole.admin and comment.user_id != current_user.id:
        raise AppError(403, "FORBIDDEN", "Solo puedes eliminar tus propios comentarios.")

    db.delete(comment)
    db.commit()