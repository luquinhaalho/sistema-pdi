"""Feedback de experiência do usuário no front."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, ColunasAuditoriaMixin

if TYPE_CHECKING:
    from app.models.pessoa import Pessoa


class Feedback(ColunasAuditoriaMixin, Base):
    """Tabela `feedback` (exceção ao dump original do Workbench)."""

    __tablename__ = "feedback"

    id_feedback: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nota: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    comentario: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    pagina: Mapped[str] = mapped_column(String(120), nullable=False)
    pessoa_id: Mapped[int | None] = mapped_column(ForeignKey("pessoa.id_pessoa"), nullable=True)

    pessoa: Mapped[Pessoa | None] = relationship()
