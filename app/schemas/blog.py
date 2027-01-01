from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.models import PostStatus


class CategoryCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=100)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v:
            raise ValueError("El nombre de la categoría no puede estar vacío.")
        return v


class CategoryUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=100)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v:
            raise ValueError("El nombre de la categoría no puede estar vacío.")
        return v


class CategoryResponse(BaseModel):
    id: int
    name: str
    slug: str

    class Config:
        from_attributes = True


class TagCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=80)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v:
            raise ValueError("El nombre de la etiqueta no puede estar vacío.")
        return v


class TagUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=80)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v:
            raise ValueError("El nombre de la etiqueta no puede estar vacío.")
        return v


class TagResponse(BaseModel):
    id: int
    name: str
    slug: str

    class Config:
        from_attributes = True


class PostCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=3, max_length=220)
    content: str = Field(min_length=10)
    status: PostStatus = PostStatus.draft
    category_id: Optional[int] = None
    tag_ids: list[int] = Field(default_factory=list)

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        if not v:
            raise ValueError("El título no puede estar vacío.")
        return v

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        if len(v) < 10:
            raise ValueError("El contenido debe tener al menos 10 caracteres.")
        return v


class PostUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: Optional[str] = Field(default=None, min_length=3, max_length=220)
    content: Optional[str] = Field(default=None, min_length=10)
    status: Optional[PostStatus] = None
    category_id: Optional[int] = None
    tag_ids: Optional[list[int]] = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not v:
            raise ValueError("El título no puede estar vacío.")
        return v

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v) < 10:
            raise ValueError("El contenido debe tener al menos 10 caracteres.")
        return v


class AuthorSummary(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


class PostResponse(BaseModel):
    id: int
    title: str
    slug: str
    content: str
    status: PostStatus
    author_id: int
    category_id: Optional[int]
    author: AuthorSummary
    category: Optional[CategoryResponse] = None
    tags: list[TagResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PaginatedPostsResponse(BaseModel):
    items: list[PostResponse]
    page: int
    limit: int
    total: int
    totalPages: int


class CommentCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def no_blank_spaces(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("El comentario no puede estar vacío ni contener solo espacios.")
        return stripped


class CommentUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def no_blank_spaces(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("El comentario no puede estar vacío ni contener solo espacios.")
        return stripped


class CommentResponse(BaseModel):
    id: int
    content: str
    post_id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True