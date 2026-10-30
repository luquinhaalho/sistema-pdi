"""Pessoa, especializações, login (RBAC) e vínculo indicador–pessoa."""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, ColunasAuditoriaMixin
from app.models.enums import (
    CategoriaPessoa,
    GeneroPessoaFisica,
    PerfilLogin,
    TipoPessoa,
    TipoResponsabilidade,
)

if TYPE_CHECKING:
    from app.models.execucao import PessoaMetaIndicador
    from app.models.objetivo import Indicador
    from app.models.planejamento import PlanejamentoEstrategico


class Pessoa(ColunasAuditoriaMixin, Base):
    """Tabela `pessoa`. Credencial de senha: `senha_hash` (até 200 chars, bcrypt)."""

    __tablename__ = "pessoa"

    id_pessoa: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    senha_hash: Mapped[str] = mapped_column(String(200), nullable=False)
    id_unidade: Mapped[int] = mapped_column(Integer, nullable=False)
    nome: Mapped[str | None] = mapped_column(String(100), nullable=True, unique=True)
    categoria: Mapped[CategoriaPessoa] = mapped_column(
        Enum(CategoriaPessoa, native_enum=True, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    tipo: Mapped[TipoPessoa | None] = mapped_column(
        Enum(TipoPessoa, native_enum=True, values_callable=lambda x: [e.value for e in x]),
        nullable=True,
    )

    logins: Mapped[list[PessoaLogin]] = relationship(back_populates="pessoa")
    fisica: Mapped[PessoaFisica | None] = relationship(back_populates="pessoa", uselist=False)
    juridica: Mapped[PessoaJuridica | None] = relationship(back_populates="pessoa", uselist=False)
    planejamentos: Mapped[list[PlanejamentoEstrategico]] = relationship(back_populates="pessoa")
    indicadores_vinculo: Mapped[list[IndicadorPessoa]] = relationship(back_populates="pessoa")
    execucoes_vinculo: Mapped[list[PessoaMetaIndicador]] = relationship(back_populates="pessoa")


class PessoaFisica(ColunasAuditoriaMixin, Base):
    """Tabela `pessoa_fisica`. Dump sem PK; o ORM usa `pessoa_id` só internamente."""

    __tablename__ = "pessoa_fisica"

    pessoa_id: Mapped[int] = mapped_column(
        ForeignKey("pessoa.id_pessoa"),
        primary_key=True,
    )
    cpf: Mapped[str] = mapped_column(String(11), nullable=False, unique=True)
    rg: Mapped[str | None] = mapped_column(String(20), nullable=True)
    data_nascimento: Mapped[date] = mapped_column(Date, nullable=False)
    genero: Mapped[GeneroPessoaFisica] = mapped_column(
        Enum(
            GeneroPessoaFisica,
            native_enum=True,
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=False,
        default=GeneroPessoaFisica.NAO_INFORMADO,
    )

    pessoa: Mapped[Pessoa] = relationship(back_populates="fisica")


class PessoaJuridica(ColunasAuditoriaMixin, Base):
    """Tabela `pessoa_juridica`. Dump sem PK; o ORM usa `pessoa_id` só internamente."""

    __tablename__ = "pessoa_juridica"

    pessoa_id: Mapped[int] = mapped_column(
        ForeignKey("pessoa.id_pessoa"),
        primary_key=True,
    )
    cnpj: Mapped[str | None] = mapped_column(String(14), nullable=True, unique=True)
    razao_social: Mapped[str | None] = mapped_column(String(255), nullable=True)
    nome_fantasia: Mapped[str | None] = mapped_column(String(255), nullable=True)

    pessoa: Mapped[Pessoa] = relationship(back_populates="juridica")


class PessoaLogin(ColunasAuditoriaMixin, Base):
    """Tabela `pessoa_login`. `perfil` alimenta o RBAC. `senha` não autentica a API."""

    __tablename__ = "pessoa_login"

    id_pessoa_login: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    senha: Mapped[str | None] = mapped_column(String(45), nullable=True)
    perfil: Mapped[PerfilLogin] = mapped_column(
        Enum(PerfilLogin, native_enum=True, values_callable=lambda x: [e.value for e in x]),
        nullable=False,
    )
    pessoa_id: Mapped[int] = mapped_column(ForeignKey("pessoa.id_pessoa"), nullable=False)

    pessoa: Mapped[Pessoa] = relationship(back_populates="logins")


class IndicadorPessoa(ColunasAuditoriaMixin, Base):
    """Tabela `indicador_pessoa`: responsável ou apoio de um indicador."""

    __tablename__ = "indicador_pessoa"

    idindicador_pessoa: Mapped[int] = mapped_column(
        Integer, primary_key=True, autoincrement=False
    )
    indicadores_id_indicador: Mapped[int] = mapped_column(
        ForeignKey("indicadores.id_indicador"),
        nullable=False,
    )
    pessoa_id_pessoa: Mapped[int] = mapped_column(ForeignKey("pessoa.id_pessoa"), nullable=False)
    tipo_de_responsabilidade: Mapped[TipoResponsabilidade | None] = mapped_column(
        Enum(
            TipoResponsabilidade,
            native_enum=True,
            values_callable=lambda x: [e.value for e in x],
        ),
        nullable=True,
    )

    indicador: Mapped[Indicador] = relationship(back_populates="pessoas_vinculo")
    pessoa: Mapped[Pessoa] = relationship(back_populates="indicadores_vinculo")
