from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from app.models import PostStatus


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class CategoryUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class CategoryResponse(BaseModel):
    id: int
    name: str
    slug: str

    class Config:
        from_attributes = True


class TagCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)


class TagUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=80)


class TagResponse(BaseModel):
    id: int
    name: str
    slug: str

    class Config:
        from_attributes = True


class PostCreate(BaseModel):
    title: str = Field(min_length=3, max_length=220)
    content: str = Field(min_length=10)
    status: PostStatus = PostStatus.draft
    category_id: Optional[int] = None
    tag_ids: list[int] = Field(default_factory=list)


class PostUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=220)
    content: Optional[str] = Field(default=None, min_length=10)
    status: Optional[PostStatus] = None
    category_id: Optional[int] = None
    tag_ids: Optional[list[int]] = None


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
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def no_blank_spaces(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("El comentario no puede estar vacío ni contener solo espacios.")
        return stripped


class CommentUpdate(BaseModel):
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