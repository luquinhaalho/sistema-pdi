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
from app.models.pdi import Pdi
from app.schemas.catalogo import ObjetivoCreate, ObjetivoOut, ObjetivoUpdate
from app.schemas.common import Page
from app.services.escopo import aplicar_visibilidade_objetivo, objetivo_visivel

router = APIRouter(prefix="/objetivos", tags=["objetivos"])


def _obter(db: Session, id_objetivo: int) -> ObjetivoEstrategico:
    row = db.get(ObjetivoEstrategico, id_objetivo)
    if row is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    return row


def _exigir_pdi(db: Session, id_pdi: int) -> None:
    if db.get(Pdi, id_pdi) is None:
        nao_encontrado("PDI não encontrado.")


@router.get("", response_model=Page[ObjetivoOut], summary="Listar objetivos")
def listar(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
    id_pdi: int | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[ObjetivoOut]:
    """Catálogo no recorte da unidade (visão global vê todos). Opcional: `id_pdi`."""
    stmt = select(ObjetivoEstrategico)
    stmt = aplicar_visibilidade_objetivo(stmt, user)
    if id_pdi is not None:
        stmt = stmt.where(ObjetivoEstrategico.id_pdi == id_pdi)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(
        stmt.order_by(ObjetivoEstrategico.codigo).offset(offset).limit(limit)
    ).all()
    return Page(items=list(rows), total=total, limit=limit, offset=offset)


@router.get("/{id_objetivo}", response_model=ObjetivoOut, summary="Detalhar objetivo")
def detalhar(
    id_objetivo: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> ObjetivoEstrategico:
    """Um objetivo pelo id, se estiver no recorte da unidade."""
    row = _obter(db, id_objetivo)
    if not objetivo_visivel(db, row.id_objetivo, user):
        nao_encontrado("Objetivo estratégico não encontrado.")
    return row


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
    _exigir_pdi(db, payload.id_pdi)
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
    if "id_pdi" in dados:
        _exigir_pdi(db, dados["id_pdi"])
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
