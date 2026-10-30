"""Planejamento estratégico, recorte por objetivo e notificações."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.mysql import TINYINT, YEAR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, ColunasAuditoriaMixin
from app.models.enums import Consecucao

if TYPE_CHECKING:
    from app.models.execucao import ExecucaoMeta
    from app.models.objetivo import ObjetivoEstrategico
    from app.models.pessoa import Pessoa


class PlanejamentoEstrategico(ColunasAuditoriaMixin, Base):
    """Tabela `planejamento_estrategico`."""

    __tablename__ = "planejamento_estrategico"

    idplanejamento: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pessoa_id_pessoa: Mapped[int] = mapped_column(ForeignKey("pessoa.id_pessoa"), nullable=False)
    nome: Mapped[str | None] = mapped_column(String(120), nullable=True)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)

    pessoa: Mapped[Pessoa] = relationship(back_populates="planejamentos")
    objetivos: Mapped[list[PlanejamentoGeralObjetivo]] = relationship(
        back_populates="planejamento",
    )


class PlanejamentoGeralObjetivo(ColunasAuditoriaMixin, Base):
    """Tabela `planejamento_meta` (andamento e consecução do objetivo no PDI)."""

    __tablename__ = "planejamento_meta"

    id_planejamento_meta: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    prazo_final: Mapped[int] = mapped_column(YEAR, nullable=False)
    id_unidade: Mapped[int | None] = mapped_column(Integer, nullable=True)
    percentual_andamento: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    percentual_manual: Mapped[int] = mapped_column(TINYINT(1), nullable=False, default=0)
    percentual_manual_por: Mapped[int | None] = mapped_column(
        ForeignKey("pessoa.id_pessoa", ondelete="SET NULL"),
        nullable=True,
    )
    percentual_manual_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    consecucao: Mapped[Consecucao | None] = mapped_column(
        Enum(Consecucao, native_enum=True, values_callable=lambda x: [e.value for e in x]),
        nullable=True,
        default=Consecucao.NAO_CONCLUIDA,
    )
    objetivos_estrategicos_id_objetivo: Mapped[int] = mapped_column(
        ForeignKey("objetivos_estrategicos.id_objetivo"),
        nullable=False,
    )
    planejamento_idplanejamento: Mapped[int] = mapped_column(
        ForeignKey("planejamento_estrategico.idplanejamento"),
        nullable=False,
    )

    objetivo: Mapped[ObjetivoEstrategico] = relationship(back_populates="planejamentos_gerais")
    planejamento: Mapped[PlanejamentoEstrategico] = relationship(back_populates="objetivos")
    notificacoes: Mapped[list[Notificacao]] = relationship(back_populates="planejamento_geral")
    execucoes: Mapped[list[ExecucaoMeta]] = relationship(back_populates="planejamento_geral")


class Notificacao(ColunasAuditoriaMixin, Base):
    """Tabela `notificacoes`."""

    __tablename__ = "notificacoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    mensagem: Mapped[str] = mapped_column(Text, nullable=False)
    lida: Mapped[int] = mapped_column(TINYINT(1), nullable=False)
    link: Mapped[str | None] = mapped_column(String(255), nullable=True)
    data_criacao: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    planejamento_meta_id_planejamento_meta: Mapped[int] = mapped_column(
        ForeignKey("planejamento_meta.id_planejamento_meta"),
        nullable=False,
    )

    planejamento_geral: Mapped[PlanejamentoGeralObjetivo] = relationship(
        back_populates="notificacoes",
    )
