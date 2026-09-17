"""Declaração da Base do SQLAlchemy 2.x e colunas de auditoria do dump."""

from datetime import datetime

from sqlalchemy import DateTime, MetaData, text
from sqlalchemy.dialects.mysql import TIMESTAMP
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Convenção de nomes ajuda o Alembic no futuro, sem alterar o schema MySQL.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base declarativa. `create_all` não deve ser usado para mudar o banco."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class ColunasAuditoriaMixin:
    """Espelha `data_lancamento` e `data_ultima_atualizacao` do dump Workbench.

    O `ON UPDATE CURRENT_TIMESTAMP` continua sendo responsabilidade do MySQL.
    """

    data_lancamento: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    data_ultima_atualizacao: Mapped[datetime | None] = mapped_column(
        TIMESTAMP,
        nullable=True,
        server_default=text("CURRENT_TIMESTAMP"),
    )
