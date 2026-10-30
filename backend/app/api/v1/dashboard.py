"""Resumo para o painel: totais, andamento, não lidas e lançamentos recentes."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.v1.execucoes import _para_saida
from app.core.rbac import TODOS
from app.models.enums import Consecucao
from app.models.execucao import ExecucaoMeta
from app.models.objetivo import Indicador, ObjetivoEstrategico, ObjetivoMeta
from app.models.planejamento import Notificacao, PlanejamentoGeralObjetivo
from app.schemas.dashboard import AndamentoDashboard, DashboardOut, TotaisDashboard
from app.services.escopo import (
    aplicar_visibilidade_indicador,
    aplicar_visibilidade_meta,
    aplicar_visibilidade_objetivo,
    aplicar_visibilidade_planejamento,
)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


def _base_planejamento(user: AuthenticatedUser):
    stmt = (
        select(PlanejamentoGeralObjetivo)
        .join(PlanejamentoGeralObjetivo.planejamento)
    )
    return aplicar_visibilidade_planejamento(stmt, user)


@router.get("", response_model=DashboardOut, summary="Resumo do painel")
def resumo(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> DashboardOut:
    """Uma chamada para o front montar cards e a lista recente, sem recarregar a página."""
    stmt_obj = aplicar_visibilidade_objetivo(select(ObjetivoEstrategico), user)
    objetivos = (
        db.scalar(select(func.count()).select_from(stmt_obj.order_by(None).subquery())) or 0
    )
    stmt_meta = aplicar_visibilidade_meta(select(ObjetivoMeta), user)
    metas = (
        db.scalar(select(func.count()).select_from(stmt_meta.order_by(None).subquery())) or 0
    )
    stmt_ind = aplicar_visibilidade_indicador(select(Indicador), user)
    indicadores = (
        db.scalar(select(func.count()).select_from(stmt_ind.order_by(None).subquery())) or 0
    )

    base = _base_planejamento(user).subquery()
    planejamentos = db.scalar(select(func.count()).select_from(base)) or 0
    media = db.scalar(select(func.avg(base.c.percentual_andamento))) or Decimal("0")
    concluidas = db.scalar(
        select(func.count()).select_from(base).where(base.c.consecucao == Consecucao.CONCLUIDA.value)
    ) or 0
    nao_concluidas = db.scalar(
        select(func.count())
        .select_from(base)
        .where(base.c.consecucao == Consecucao.NAO_CONCLUIDA.value)
    ) or 0

    notas = (
        select(Notificacao)
        .join(Notificacao.planejamento_geral)
        .join(PlanejamentoGeralObjetivo.planejamento)
        .where(Notificacao.lida == 0)
    )
    notas = aplicar_visibilidade_planejamento(notas, user)
    nao_lidas = db.scalar(select(func.count()).select_from(notas.order_by(None).subquery())) or 0

    execucoes_stmt = (
        select(ExecucaoMeta)
        .join(
            PlanejamentoGeralObjetivo,
            PlanejamentoGeralObjetivo.id_planejamento_meta == ExecucaoMeta.pessoa_meta_id_pessoa_meta,
        )
        .join(PlanejamentoGeralObjetivo.planejamento)
        .options(selectinload(ExecucaoMeta.indicadores_execucao))
    )
    execucoes_stmt = aplicar_visibilidade_planejamento(execucoes_stmt, user)
    recentes = db.scalars(
        execucoes_stmt.order_by(ExecucaoMeta.meta_indicadorcol.desc()).limit(5)
    ).all()

    return DashboardOut(
        totais=TotaisDashboard(
            objetivos=objetivos,
            metas=metas,
            indicadores=indicadores,
            planejamentos_objetivo=planejamentos,
        ),
        andamento=AndamentoDashboard(
            media_percentual=Decimal(media).quantize(Decimal("0.01")),
            concluidas=concluidas,
            nao_concluidas=nao_concluidas,
        ),
        notificacoes_nao_lidas=nao_lidas,
        execucoes_recentes=[_para_saida(item) for item in recentes],
    )
