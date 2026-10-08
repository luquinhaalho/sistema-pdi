"""Tipos compartilhados de paginação e erro de domínio."""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Lista paginada. `total` é a contagem sem limit/offset."""

    items: list[T]
    total: int
    limit: int
    offset: int


class Pagination(BaseModel):
    """Query `limit` e `offset` das listagens."""

    limit: int = Field(default=50, ge=1, le=200)
    offset: int = Field(default=0, ge=0)
