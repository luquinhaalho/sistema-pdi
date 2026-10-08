"""CRUD de metas (`objetivo_metas`)."""

from datetime import datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.api.paginacao import Limit, Offset
from app.core.rbac import CATALOGO_ESCRITA, TODOS
from app.models.objetivo import ObjetivoEstrategico, ObjetivoMeta
from app.schemas.catalogo import MetaCreate, MetaOut, MetaUpdate
from app.schemas.common import Page

router = APIRouter(prefix="/metas", tags=["metas"])


def _obter(db, id_meta: int) -> ObjetivoMeta:
    row = db.get(ObjetivoMeta, id_meta)
    if row is None:
        nao_encontrado("Meta não encontrada.")
    return row


@router.get("", response_model=Page[MetaOut], summary="Listar metas")
def listar(
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
    id_objetivo: int | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[MetaOut]:
    """Filtra por objetivo quando `id_objetivo` é informado."""
    stmt = select(ObjetivoMeta)
    count_stmt = select(func.count()).select_from(ObjetivoMeta)
    if id_objetivo is not None:
        stmt = stmt.where(ObjetivoMeta.id_objetivo == id_objetivo)
        count_stmt = count_stmt.where(ObjetivoMeta.id_objetivo == id_objetivo)
    total = db.scalar(count_stmt) or 0
    rows = db.scalars(stmt.order_by(ObjetivoMeta.codigo).offset(offset).limit(limit)).all()
    return Page(items=list(rows), total=total, limit=limit, offset=offset)


@router.get("/{id_meta}", response_model=MetaOut, summary="Detalhar meta")
def detalhar(
    id_meta: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> ObjetivoMeta:
    """Uma meta pelo id."""
    return _obter(db, id_meta)


@router.post("", response_model=MetaOut, status_code=status.HTTP_201_CREATED, summary="Criar meta")
def criar(
    payload: MetaCreate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> ObjetivoMeta:
    """A meta precisa apontar para um objetivo existente."""
    if db.get(ObjetivoEstrategico, payload.id_objetivo) is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    row = ObjetivoMeta(**payload.model_dump(), data_lancamento=datetime.now())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.patch("/{id_meta}", response_model=MetaOut, summary="Atualizar meta")
def atualizar(
    id_meta: int,
    payload: MetaUpdate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> ObjetivoMeta:
    """Atualiza apenas os campos enviados."""
    row = _obter(db, id_meta)
    dados = payload.model_dump(exclude_unset=True)
    if "id_objetivo" in dados and db.get(ObjetivoEstrategico, dados["id_objetivo"]) is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    for campo, valor in dados.items():
        setattr(row, campo, valor)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/{id_meta}", status_code=status.HTTP_204_NO_CONTENT, summary="Excluir meta")
def excluir(
    id_meta: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> None:
    """Remove a meta e os indicadores em cascata, conforme o SQL."""
    row = _obter(db, id_meta)
    db.delete(row)
    db.commit()
