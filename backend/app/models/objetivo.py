"""Objetivos estratégicos, metas (`objetivo_metas`) e indicadores."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, ColunasAuditoriaMixin

if TYPE_CHECKING:
    from app.models.execucao import ExecucaoMeta, ExecucaoMetaIndicador
    from app.models.pessoa import IndicadorPessoa
    from app.models.planejamento import PlanejamentoGeralObjetivo


class ObjetivoEstrategico(ColunasAuditoriaMixin, Base):
    """Tabela `objetivos_estrategicos` (códigos tipo G-1, F-1, S-1)."""

    __tablename__ = "objetivos_estrategicos"

    id_objetivo: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(10), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    macroprocesso: Mapped[str] = mapped_column(String(100), nullable=False)

    metas: Mapped[list[ObjetivoMeta]] = relationship(
        back_populates="objetivo",
        cascade="all, delete-orphan",
    )
    planejamentos_gerais: Mapped[list[PlanejamentoGeralObjetivo]] = relationship(
        back_populates="objetivo",
    )


class ObjetivoMeta(ColunasAuditoriaMixin, Base):
    """Tabela `objetivo_metas` (códigos tipo G-1.1). Não existe tabela `metas`."""

    __tablename__ = "objetivo_metas"

    id_meta: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_objetivo: Mapped[int] = mapped_column(
        ForeignKey("objetivos_estrategicos.id_objetivo", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    codigo: Mapped[str] = mapped_column(String(10), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    prazo_sugerido: Mapped[str | None] = mapped_column(String(45), nullable=True)

    objetivo: Mapped[ObjetivoEstrategico] = relationship(back_populates="metas")
    indicadores: Mapped[list[Indicador]] = relationship(
        back_populates="meta",
        cascade="all, delete-orphan",
    )
    execucoes: Mapped[list[ExecucaoMeta]] = relationship(back_populates="meta")


class Indicador(ColunasAuditoriaMixin, Base):
    """Tabela `indicadores`. Responsável/apoio ficam em `indicador_pessoa`."""

    __tablename__ = "indicadores"

    id_indicador: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_meta: Mapped[int] = mapped_column(
        ForeignKey("objetivo_metas.id_meta", ondelete="CASCADE", onupdate="CASCADE"),
        nullable=False,
    )
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    forma_calculo: Mapped[str | None] = mapped_column(Text, nullable=True)
    periodicidade: Mapped[str | None] = mapped_column(String(50), nullable=True)

    meta: Mapped[ObjetivoMeta] = relationship(back_populates="indicadores")
    pessoas_vinculo: Mapped[list[IndicadorPessoa]] = relationship(back_populates="indicador")
    execucoes_indicador: Mapped[list[ExecucaoMetaIndicador]] = relationship(
        back_populates="indicador",
    )
