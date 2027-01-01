from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.cache import posts_cache
from app.core.database import get_db
from app.core.deps import require_role
from app.core.exceptions import AppError
from app.models import Category, Tag, UserRole
from app.schemas.blog import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
    TagCreate,
    TagResponse,
    TagUpdate,
)
from app.utils.slug import slugify

router = APIRouter(prefix="/api/v1", tags=["Taxonomies"])


@router.get("/categories", response_model=list[CategoryResponse])
def list_categories(db: Session = Depends(get_db)):
    return db.query(Category).order_by(Category.name.asc()).all()


@router.post("/categories", response_model=CategoryResponse, status_code=201)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    _=Depends(require_role(UserRole.admin)),
):
    name = payload.name.strip()
    slug = slugify(name)
    if db.query(Category).filter((Category.name == name) | (Category.slug == slug)).first():
        raise AppError(400, "CATEGORY_EXISTS", "La categoría ya existe.")

    category = Category(name=name, slug=slug)
    db.add(category)
    db.commit()
    db.refresh(category)
    posts_cache.invalidate_prefix("posts:")
    return category


@router.put("/categories/{category_id}", response_model=CategoryResponse)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role(UserRole.admin)),
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise AppError(404, "CATEGORY_NOT_FOUND", "Categoría no encontrada.")

    name = payload.name.strip()
    slug = slugify(name)
    exists = (
        db.query(Category)
        .filter(((Category.name == name) | (Category.slug == slug)), Category.id != category_id)
        .first()
    )
    if exists:
        raise AppError(400, "CATEGORY_EXISTS", "Ya existe otra categoría con ese nombre.")

    category.name = name
    category.slug = slug
    db.commit()
    db.refresh(category)
    posts_cache.invalidate_prefix("posts:")
    return category


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role(UserRole.admin)),
):
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise AppError(404, "CATEGORY_NOT_FOUND", "Categoría no encontrada.")

    db.delete(category)
    db.commit()
    posts_cache.invalidate_prefix("posts:")


@router.get("/tags", response_model=list[TagResponse])
def list_tags(db: Session = Depends(get_db)):
    return db.query(Tag).order_by(Tag.name.asc()).all()


@router.post("/tags", response_model=TagResponse, status_code=201)
def create_tag(
    payload: TagCreate,
    db: Session = Depends(get_db),
    _=Depends(require_role(UserRole.admin)),
):
    name = payload.name.strip()
    slug = slugify(name)
    if db.query(Tag).filter((Tag.name == name) | (Tag.slug == slug)).first():
        raise AppError(400, "TAG_EXISTS", "La etiqueta ya existe.")

    tag = Tag(name=name, slug=slug)
    db.add(tag)
    db.commit()
    db.refresh(tag)
    posts_cache.invalidate_prefix("posts:")
    return tag


@router.put("/tags/{tag_id}", response_model=TagResponse)
def update_tag(
    tag_id: int,
    payload: TagUpdate,
    db: Session = Depends(get_db),
    _=Depends(require_role(UserRole.admin)),
):
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise AppError(404, "TAG_NOT_FOUND", "Etiqueta no encontrada.")

    name = payload.name.strip()
    slug = slugify(name)
    exists = (
        db.query(Tag)
        .filter(((Tag.name == name) | (Tag.slug == slug)), Tag.id != tag_id)
        .first()
    )
    if exists:
        raise AppError(400, "TAG_EXISTS", "Ya existe otra etiqueta con ese nombre.")

    tag.name = name
    tag.slug = slug
    db.commit()
    db.refresh(tag)
    posts_cache.invalidate_prefix("posts:")
    return tag


@router.delete("/tags/{tag_id}", status_code=204)
def delete_tag(
    tag_id: int,
    db: Session = Depends(get_db),
    _=Depends(require_role(UserRole.admin)),
):
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise AppError(404, "TAG_NOT_FOUND", "Etiqueta no encontrada.")

    db.delete(tag)
    db.commit()
    posts_cache.invalidate_prefix("posts:")