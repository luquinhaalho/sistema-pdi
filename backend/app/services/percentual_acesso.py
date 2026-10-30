"""Quem pode informar/editar percentual de andamento nos lançamentos.

Regra de negócio: Administrador, ou usuários da unidade PROPLAN com
categoria Instituição ou Técnico.
"""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import AuthenticatedUser
from app.models.enums import CategoriaPessoa, PerfilLogin
from app.models.pessoa import Pessoa

_CATEGORIAS_PERCENTUAL = (CategoriaPessoa.INSTITUICAO, CategoriaPessoa.TECNICO)
_NOME_UNIDADE_PROPLAN = "PROPLAN"


def id_unidade_proplan(db: Session) -> int | None:
    """`id_pessoa` da unidade PROPLAN (convenção de `id_unidade`)."""
    return db.scalar(
        select(Pessoa.id_pessoa).where(
            Pessoa.categoria == CategoriaPessoa.UNIDADE,
            func.upper(Pessoa.nome) == _NOME_UNIDADE_PROPLAN,
        )
    )


def pode_alterar_percentual(db: Session, user: AuthenticatedUser) -> bool:
    """True se Administrador, ou da PROPLAN com Instituição/Técnico."""
    if user.perfil == PerfilLogin.ADMINISTRADOR:
        return True
    proplan_id = id_unidade_proplan(db)
    if proplan_id is None:
        return False
    return (
        user.pessoa.id_unidade == proplan_id
        and user.pessoa.categoria in _CATEGORIAS_PERCENTUAL
    )


def exigir_alterar_percentual(db: Session, user: AuthenticatedUser) -> None:
    """403 se o usuário não pode alterar percentual."""
    if not pode_alterar_percentual(db, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "FORBIDDEN",
                "message": (
                    "Somente Administrador ou usuários da PROPLAN com categoria "
                    "Instituição ou Técnico podem informar ou editar o percentual."
                ),
            },
        )
