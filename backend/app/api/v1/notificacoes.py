"""Notificações geradas pelos lançamentos de andamento."""

from fastapi import APIRouter, Depends, status
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.api.paginacao import Limit, Offset
from app.core.rbac import TODOS
from app.models.planejamento import Notificacao, PlanejamentoGeralObjetivo
from app.schemas.common import Page
from app.schemas.notificacao import NotificacaoOut
from app.services.escopo import aplicar_visibilidade_planejamento, notificacao_visivel

router = APIRouter(prefix="/notificacoes", tags=["notificações"])


def _carregar(db, id_notificacao: int) -> Notificacao:
    row = db.scalar(
        select(Notificacao)
        .where(Notificacao.id == id_notificacao)
        .options(
            selectinload(Notificacao.planejamento_geral).selectinload(
                PlanejamentoGeralObjetivo.planejamento
            )
        )
    )
    if row is None or not row.planejamento_geral:
        nao_encontrado("Notificação não encontrada.")
    return row


@router.get("", response_model=Page[NotificacaoOut], summary="Listar notificações")
def listar(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
    somente_nao_lidas: bool = False,
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[NotificacaoOut]:
    """Notificações do recorte do perfil. `somente_nao_lidas=true` esconde as já vistas."""
    stmt = (
        select(Notificacao)
        .join(Notificacao.planejamento_geral)
        .join(PlanejamentoGeralObjetivo.planejamento)
    )
    stmt = aplicar_visibilidade_planejamento(stmt, user)
    if somente_nao_lidas:
        stmt = stmt.where(Notificacao.lida == 0)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(stmt.order_by(Notificacao.id.desc()).offset(offset).limit(limit)).all()
    return Page(
        items=[NotificacaoOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/{id_notificacao}/lida",
    response_model=NotificacaoOut,
    status_code=status.HTTP_200_OK,
    summary="Marcar notificação como lida",
)
def marcar_lida(
    id_notificacao: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> Notificacao:
    """Um clique marca a notificação como lida."""
    row = _carregar(db, id_notificacao)
    if not notificacao_visivel(row, user):
        nao_encontrado("Notificação não encontrada.")
    row.lida = 1
    db.commit()
    db.refresh(row)
    return row
