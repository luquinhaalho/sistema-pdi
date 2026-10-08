"""Parâmetros de paginação repetidos nas listagens."""

from typing import Annotated

from fastapi import Query

Limit = Annotated[int, Query(ge=1, le=200, description="Quantidade máxima de itens")]
Offset = Annotated[int, Query(ge=0, description="Itens pulados a partir do início")]
