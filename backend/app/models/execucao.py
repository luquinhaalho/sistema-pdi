"""Execução de meta, evidências e percentuais por indicador."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, ColunasAuditoriaMixin

if TYPE_CHECKING:
    from app.models.objetivo import Indicador, ObjetivoMeta
    from app.models.pessoa import Pessoa
    from app.models.planejamento import PlanejamentoGeralObjetivo


class ExecucaoMeta(ColunasAuditoriaMixin, Base):
    """Tabela `execucao_meta`. Evidências: `comprovante_path` e `anexo_path`."""

    __tablename__ = "execucao_meta"

    meta_indicadorcol: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    pessoa_meta_id_pessoa_meta: Mapped[int] = mapped_column(
        ForeignKey("planejamento_geral_objetivo.id_planejamento_meta"),
        nullable=False,
    )
    percentual_de_andamento: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)
    Id_meta_indicador: Mapped[str | None] = mapped_column("Id_meta_indicador", String(45), nullable=True)
    comprovante_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    anexo_path: Mapped[str | None] = mapped_column(String(300), nullable=True)
    objetivo_metas_id_meta: Mapped[int] = mapped_column(
        ForeignKey("objetivo_metas.id_meta"),
        nullable=False,
    )

    planejamento_geral: Mapped[PlanejamentoGeralObjetivo] = relationship(
        back_populates="execucoes",
    )
    meta: Mapped[ObjetivoMeta] = relationship(back_populates="execucoes")
    pessoas_execucao: Mapped[list[PessoaMetaIndicador]] = relationship(back_populates="execucao")
    indicadores_execucao: Mapped[list[ExecucaoMetaIndicador]] = relationship(
        back_populates="execucao",
    )


class PessoaMetaIndicador(ColunasAuditoriaMixin, Base):
    """Tabela `pessoa_meta_indicador`: quem executa o lançamento da meta."""

    __tablename__ = "pessoa_meta_indicador"

    idpessoa_meta_indicador: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    meta_indicador_meta_indicadorcol: Mapped[int] = mapped_column(
        ForeignKey("execucao_meta.meta_indicadorcol"),
        nullable=False,
    )
    pessoa_id_pessoa: Mapped[int] = mapped_column(ForeignKey("pessoa.id_pessoa"), nullable=False)

    execucao: Mapped[ExecucaoMeta] = relationship(back_populates="pessoas_execucao")
    pessoa: Mapped[Pessoa] = relationship(back_populates="execucoes_vinculo")


class ExecucaoMetaIndicador(ColunasAuditoriaMixin, Base):
    """Tabela `execucao_meta_indicador`: andamento por indicador na execução."""

    __tablename__ = "execucao_meta_indicador"

    idexecucao_meta_indicador: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=True
    )
    indicadores_id_indicador: Mapped[int] = mapped_column(
        ForeignKey("indicadores.id_indicador"),
        nullable=False,
    )
    execucao_meta_meta_indicadorcol: Mapped[int] = mapped_column(
        ForeignKey("execucao_meta.meta_indicadorcol"),
        nullable=False,
    )
    percentual_de_andamento: Mapped[Decimal | None] = mapped_column(Numeric(5, 2), nullable=True)

    indicador: Mapped[Indicador] = relationship(back_populates="execucoes_indicador")
    execucao: Mapped[ExecucaoMeta] = relationship(back_populates="indicadores_execucao")
