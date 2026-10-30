"""CRUD de metas (`objetivo_metas`)."""

from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.api.paginacao import Limit, Offset
from app.core.rbac import CATALOGO_ESCRITA, PLANEJAMENTO_ESCRITA, TODOS
from app.models.objetivo import ObjetivoEstrategico, ObjetivoMeta
from app.models.planejamento import PlanejamentoGeralObjetivo

from app.schemas.catalogo import MetaCreate, MetaOut, MetaPercentualUpdate, MetaUpdate
from app.schemas.common import Page
from app.services.escopo import aplicar_visibilidade_meta, objetivo_visivel
from app.services.recalculo import (
    atualizar_meta_automatica,
    marcar_override_meta,
    media_indicadores_meta,
    nome_pessoa,
    percentuais_iguais,
    recalcular_planejamento,
)

router = APIRouter(prefix="/metas", tags=["metas"])


def _obter(db, id_meta: int) -> ObjetivoMeta:
    row = db.get(ObjetivoMeta, id_meta)
    if row is None:
        nao_encontrado("Meta não encontrada.")
    return row


def _para_meta(db, row: ObjetivoMeta) -> MetaOut:
    automatico = media_indicadores_meta(db, row.id_meta)
    manual = bool(row.percentual_manual)
    return MetaOut(
        id_meta=row.id_meta,
        id_objetivo=row.id_objetivo,
        codigo=row.codigo,
        descricao=row.descricao,
        prazo_sugerido=row.prazo_sugerido,
        percentual_andamento=row.percentual_andamento,
        percentual_automatico=automatico,
        percentual_manual=manual,
        percentual_manual_por=row.percentual_manual_por if manual else None,
        percentual_manual_por_nome=(
            nome_pessoa(db, row.percentual_manual_por) if manual else None
        ),
        percentual_manual_em=row.percentual_manual_em if manual else None,
        data_lancamento=row.data_lancamento,
        data_ultima_atualizacao=row.data_ultima_atualizacao,
    )


def _recalcular_planejamentos_da_meta(db, id_objetivo: int) -> None:
    rows = db.scalars(
        select(PlanejamentoGeralObjetivo).where(
            PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo == id_objetivo
        )
    ).all()
    for planejamento in rows:
        recalcular_planejamento(db, planejamento, forcar=False)


@router.get("", response_model=Page[MetaOut], summary="Listar metas")
def listar(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
    id_objetivo: int | None = None,
    id_pdi: int | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[MetaOut]:
    """Filtra por objetivo, ciclo PDI e unidade (exceto visão global)."""
    stmt = select(ObjetivoMeta)
    stmt = aplicar_visibilidade_meta(stmt, user)
    if id_pdi is not None:
        stmt = stmt.join(
            ObjetivoEstrategico, ObjetivoEstrategico.id_objetivo == ObjetivoMeta.id_objetivo
        ).where(ObjetivoEstrategico.id_pdi == id_pdi)
    if id_objetivo is not None:
        stmt = stmt.where(ObjetivoMeta.id_objetivo == id_objetivo)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.order_by(ObjetivoMeta.codigo).offset(offset).limit(limit)).all()
    return Page(
        items=[_para_meta(db, row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{id_meta}", response_model=MetaOut, summary="Detalhar meta")
def detalhar(
    id_meta: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> MetaOut:
    """Uma meta pelo id, se o objetivo estiver no recorte da unidade."""
    row = _obter(db, id_meta)
    if not objetivo_visivel(db, row.id_objetivo, user):
        nao_encontrado("Meta não encontrada.")
    return _para_meta(db, row)


@router.post("", response_model=MetaOut, status_code=status.HTTP_201_CREATED, summary="Criar meta")
def criar(
    payload: MetaCreate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> MetaOut:
    """A meta precisa apontar para um objetivo existente."""
    if db.get(ObjetivoEstrategico, payload.id_objetivo) is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    row = ObjetivoMeta(**payload.model_dump(), data_lancamento=datetime.now())
    db.add(row)
    db.commit()
    db.refresh(row)
    return _para_meta(db, row)


@router.patch("/{id_meta}", response_model=MetaOut, summary="Atualizar meta")
def atualizar(
    id_meta: int,
    payload: MetaUpdate,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> MetaOut:
    """Atualiza apenas os campos enviados."""
    row = _obter(db, id_meta)
    dados = payload.model_dump(exclude_unset=True)
    if "id_objetivo" in dados and db.get(ObjetivoEstrategico, dados["id_objetivo"]) is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    for campo, valor in dados.items():
        setattr(row, campo, valor)
    db.commit()
    db.refresh(row)
    return _para_meta(db, row)


@router.put(
    "/{id_meta}/percentual",
    response_model=MetaOut,
    summary="Definir percentual manual da meta",
)
def definir_percentual(
    id_meta: int,
    payload: MetaPercentualUpdate,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> MetaOut:
    """Marca override se o valor diferir da média dos indicadores."""
    row = _obter(db, id_meta)
    automatico = media_indicadores_meta(db, row.id_meta)
    if automatico is not None and percentuais_iguais(payload.percentual_andamento, automatico):
        atualizar_meta_automatica(db, row, forcar=True)
    elif automatico is None and percentuais_iguais(
        payload.percentual_andamento, Decimal("0")
    ):
        atualizar_meta_automatica(db, row, forcar=True)
        row.percentual_andamento = None
    else:
        marcar_override_meta(
            row, percentual=payload.percentual_andamento, id_pessoa=user.id_pessoa
        )
    _recalcular_planejamentos_da_meta(db, row.id_objetivo)
    db.commit()
    db.refresh(row)
    return _para_meta(db, row)


@router.post(
    "/{id_meta}/recalcular",
    response_model=MetaOut,
    summary="Recalcular percentual automático da meta",
)
def recalcular(
    id_meta: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> MetaOut:
    """Remove override e grava a média dos indicadores; atualiza planejamentos."""
    row = _obter(db, id_meta)
    atualizar_meta_automatica(db, row, forcar=True)
    _recalcular_planejamentos_da_meta(db, row.id_objetivo)
    db.commit()
    db.refresh(row)
    return _para_meta(db, row)


@router.delete("/{id_meta}", status_code=status.HTTP_204_NO_CONTENT, summary="Excluir meta")
def excluir(
    id_meta: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(*CATALOGO_ESCRITA)),
) -> None:
    """Remove a meta e os indicadores em cascata, conforme o SQL."""
    row = _obter(db, id_meta)
    id_objetivo = row.id_objetivo
    db.delete(row)
    db.flush()
    _recalcular_planejamentos_da_meta(db, id_objetivo)
    db.commit()
