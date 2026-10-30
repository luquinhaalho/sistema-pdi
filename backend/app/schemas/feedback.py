"""Entrada e saída de feedback do front."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FeedbackCreate(BaseModel):
    """Envio do widget: nota 1–5 e comentário opcional."""

    nota: int = Field(ge=1, le=5)
    comentario: str | None = Field(default=None, max_length=1000)
    pagina: str = Field(min_length=1, max_length=120)


class FeedbackOut(BaseModel):
    """Item na lista do administrador."""

    model_config = ConfigDict(from_attributes=True)

    id_feedback: int
    nota: int
    comentario: str | None = None
    pagina: str
    pessoa_id: int | None = None
    nome_pessoa: str | None = None
    email_pessoa: str | None = None
    data_lancamento: datetime | None = None


class FeedbackContagemNota(BaseModel):
    """Quantidade de respostas por emoji/nota."""

    nota: int
    total: int


class FeedbackResumoOut(BaseModel):
    """Painel admin: totais por nota + lista recente."""

    total: int
    por_nota: list[FeedbackContagemNota]
    itens: list[FeedbackOut]
