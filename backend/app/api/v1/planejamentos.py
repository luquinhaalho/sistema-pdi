"""Planejamento estratégico e o andamento por objetivo."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.api.paginacao import Limit, Offset
from app.core.rbac import PLANEJAMENTO_ESCRITA, TODOS, VISAO_GLOBAL
from app.models.enums import PerfilLogin
from app.models.objetivo import ObjetivoEstrategico
from app.models.pessoa import Pessoa
from app.models.planejamento import PlanejamentoEstrategico, PlanejamentoGeralObjetivo
from app.schemas.common import Page
from app.schemas.planejamento import (
    PlanejamentoCreate,
    PlanejamentoGeralCreate,
    PlanejamentoGeralOut,
    PlanejamentoGeralUpdate,
    PlanejamentoOut,
)
from app.services.escopo import (
    aplicar_visibilidade_planejamento,
    pode_escrever_planejamento,
    unidade_para_gravar,
)

router = APIRouter(prefix="/planejamentos", tags=["planejamento"])


def _para_geral(row: PlanejamentoGeralObjetivo) -> PlanejamentoGeralOut:
    codigo = row.objetivo.codigo if row.objetivo is not None else None
    return PlanejamentoGeralOut(
        id_planejamento_meta=row.id_planejamento_meta,
        planejamento_idplanejamento=row.planejamento_idplanejamento,
        objetivos_estrategicos_id_objetivo=row.objetivos_estrategicos_id_objetivo,
        prazo_final=int(row.prazo_final),
        id_unidade=row.id_unidade,
        percentual_andamento=row.percentual_andamento,
        consecucao=row.consecucao,
        codigo_objetivo=codigo,
        data_lancamento=row.data_lancamento,
        data_ultima_atualizacao=row.data_ultima_atualizacao,
    )


def _carregar_geral(db, id_planejamento_meta: int) -> PlanejamentoGeralObjetivo:
    row = db.scalar(
        select(PlanejamentoGeralObjetivo)
        .where(PlanejamentoGeralObjetivo.id_planejamento_meta == id_planejamento_meta)
        .options(
            selectinload(PlanejamentoGeralObjetivo.planejamento),
            selectinload(PlanejamentoGeralObjetivo.objetivo),
        )
    )
    if row is None:
        nao_encontrado("Planejamento do objetivo não encontrado.")
    return row


@router.get("", response_model=Page[PlanejamentoOut], summary="Listar planejamentos")
def listar(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[PlanejamentoOut]:
    """Visão global vê todos. Os demais veem os planejamentos da própria pessoa."""
    stmt = select(PlanejamentoEstrategico)
    if user.perfil not in VISAO_GLOBAL:
        stmt = stmt.where(PlanejamentoEstrategico.pessoa_id_pessoa == user.id_pessoa)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(PlanejamentoEstrategico.idplanejamento.desc()).offset(offset).limit(limit)
    ).all()
    return Page(
        items=[PlanejamentoOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=PlanejamentoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Abrir planejamento",
)
def criar(
    payload: PlanejamentoCreate,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> PlanejamentoEstrategico:
    """Cria `planejamento_estrategico`. Gestor de Unidade só abre o próprio."""
    pessoa_id = payload.pessoa_id or user.id_pessoa
    if user.perfil not in VISAO_GLOBAL:
        pessoa_id = user.id_pessoa
    if db.get(Pessoa, pessoa_id) is None:
        nao_encontrado("Pessoa não encontrada.")
    row = PlanejamentoEstrategico(pessoa_id_pessoa=pessoa_id, data_lancamento=datetime.now())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get(
    "/objetivos",
    response_model=Page[PlanejamentoGeralOut],
    summary="Listar andamento por objetivo",
)
def listar_gerais(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
    idplanejamento: int | None = None,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[PlanejamentoGeralOut]:
    """Lista `planejamento_geral_objetivo` no recorte do perfil."""
    stmt = (
        select(PlanejamentoGeralObjetivo)
        .join(PlanejamentoGeralObjetivo.planejamento)
        .options(
            selectinload(PlanejamentoGeralObjetivo.objetivo),
            selectinload(PlanejamentoGeralObjetivo.planejamento),
        )
    )
    stmt = aplicar_visibilidade_planejamento(stmt, user)
    if idplanejamento is not None:
        stmt = stmt.where(PlanejamentoGeralObjetivo.planejamento_idplanejamento == idplanejamento)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(
        stmt.order_by(PlanejamentoGeralObjetivo.id_planejamento_meta.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return Page(
        items=[_para_geral(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/objetivos",
    response_model=PlanejamentoGeralOut,
    status_code=status.HTTP_201_CREATED,
    summary="Incluir objetivo no planejamento",
)
def criar_geral(
    payload: PlanejamentoGeralCreate,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> PlanejamentoGeralOut:
    """Abre o acompanhamento de um objetivo dentro de um planejamento."""
    planejamento = db.get(PlanejamentoEstrategico, payload.planejamento_idplanejamento)
    if planejamento is None:
        nao_encontrado("Planejamento não encontrado.")
    if db.get(ObjetivoEstrategico, payload.objetivos_estrategicos_id_objetivo) is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    if user.perfil not in VISAO_GLOBAL and planejamento.pessoa_id_pessoa != user.id_pessoa:
        if user.perfil != PerfilLogin.GESTOR_DE_UNIDADE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Acesso negado para este perfil."},
            )
    row = PlanejamentoGeralObjetivo(
        planejamento_idplanejamento=payload.planejamento_idplanejamento,
        objetivos_estrategicos_id_objetivo=payload.objetivos_estrategicos_id_objetivo,
        prazo_final=payload.prazo_final,
        percentual_andamento=payload.percentual_andamento,
        consecucao=payload.consecucao,
        id_unidade=unidade_para_gravar(user, payload.id_unidade),
        data_lancamento=datetime.now(),
    )
    db.add(row)
    db.commit()
    return _para_geral(_carregar_geral(db, row.id_planejamento_meta))


@router.patch(
    "/objetivos/{id_planejamento_meta}",
    response_model=PlanejamentoGeralOut,
    summary="Atualizar andamento planejado",
)
def atualizar_geral(
    id_planejamento_meta: int,
    payload: PlanejamentoGeralUpdate,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> PlanejamentoGeralOut:
    """Altera prazo, percentual, consecução ou unidade dentro do recorte do perfil."""
    row = _carregar_geral(db, id_planejamento_meta)
    if row.planejamento is None or not pode_escrever_planejamento(row, row.planejamento, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Acesso negado para este planejamento."},
        )
    dados = payload.model_dump(exclude_unset=True)
    if "id_unidade" in dados:
        dados["id_unidade"] = unidade_para_gravar(user, dados["id_unidade"])
    for campo, valor in dados.items():
        setattr(row, campo, valor)
    db.commit()
    return _para_geral(_carregar_geral(db, id_planejamento_meta))
