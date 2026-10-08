"""CRUD de objetivos estratégicos."""

from datetime import datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.api.paginacao import Limit, Offset
from app.core.rbac import CATALOGO_ESCRITA, TODOS
from app.models.objetivo import ObjetivoEstrategico
from app.schemas.catalogo import ObjetivoCreate, ObjetivoOut, ObjetivoUpdate
from app.schemas.common import Page

router = APIRouter(prefix="/objetivos", tags=["objetivos"])


def _obter(db: Session, id_objetivo: int) -> ObjetivoEstrategico:
    row = db.get(ObjetivoEstrategico, id_objetivo)
    if row is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    return row


@router.get("", response_model=Page[ObjetivoOut], summary="Listar objetivos")
def listar(
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[ObjetivoOut]:
    """Catálogo visível a qualquer perfil autenticado."""
    total = db.scalar(select(func.count()).select_from(ObjetivoEstrategico)) or 0
    rows = db.scalars(
        select(ObjetivoEstrategico)
        .order_by(ObjetivoEstrategico.codigo)
        .offset(offset)
        .limit(limit)
    ).all()
    return Page(items=list(rows), total=total, limit=limit, offset=offset)


@router.get("/{id_objetivo}", response_model=ObjetivoOut, summary="Detalhar objetivo")
def detalhar(
    id_objetivo: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> ObjetivoEstrategico:
    """Um objetivo pelo id."""
    return _obter(db, id_objetivo)


@router.post(
    "",
    response_model=ObjetivoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Criar objetivo",
)
def criar(
    payload: ObjetivoCreate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> ObjetivoEstrategico:
    """Somente Administrador e Gestor Estratégico."""
    row = ObjetivoEstrategico(
        **payload.model_dump(),
        data_lancamento=datetime.now(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.patch("/{id_objetivo}", response_model=ObjetivoOut, summary="Atualizar objetivo")
def atualizar(
    id_objetivo: int,
    payload: ObjetivoUpdate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> ObjetivoEstrategico:
    """Atualiza apenas os campos enviados."""
    row = _obter(db, id_objetivo)
    dados = payload.model_dump(exclude_unset=True)
    for campo, valor in dados.items():
        setattr(row, campo, valor)
    db.commit()
    db.refresh(row)
    return row


@router.delete(
    "/{id_objetivo}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir objetivo",
)
def excluir(
    id_objetivo: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> None:
    """Remove o objetivo. Metas e indicadores em cascata seguem o SQL."""
    row = _obter(db, id_objetivo)
    db.delete(row)
    db.commit()
