"""Ciclo do Plano de Desenvolvimento Institucional (PDI)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, ColunasAuditoriaMixin

if TYPE_CHECKING:
    from app.models.objetivo import ObjetivoEstrategico


class Pdi(ColunasAuditoriaMixin, Base):
    """Tabela `pdi`: ciclo plurianual (ex.: 2024–2027)."""

    __tablename__ = "pdi"

    id_pdi: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ano_inicio: Mapped[int] = mapped_column(Integer, nullable=False)
    ano_fim: Mapped[int] = mapped_column(Integer, nullable=False)
    nome: Mapped[str | None] = mapped_column(String(120), nullable=True)

    objetivos: Mapped[list[ObjetivoEstrategico]] = relationship(
        back_populates="pdi",
    )
