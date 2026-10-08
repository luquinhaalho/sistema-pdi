"""Resumo para o painel inicial."""

from decimal import Decimal

from pydantic import BaseModel

from app.schemas.execucao import ExecucaoOut


class TotaisDashboard(BaseModel):
    """Contagens do catálogo e do recorte visível ao usuário."""

    objetivos: int
    metas: int
    indicadores: int
    planejamentos_objetivo: int


class AndamentoDashboard(BaseModel):
    """Agregado de `planejamento_geral_objetivo` no escopo do perfil."""

    media_percentual: Decimal
    concluidas: int
    nao_concluidas: int


class DashboardOut(BaseModel):
    """Payload único do dashboard, para o front montar a tela em uma chamada."""

    totais: TotaisDashboard
    andamento: AndamentoDashboard
    notificacoes_nao_lidas: int
    execucoes_recentes: list[ExecucaoOut]
