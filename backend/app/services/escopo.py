"""Regras de visibilidade de planejamento, execução, notificação e catálogo."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app.api.deps import AuthenticatedUser
from app.core.rbac import VISAO_GLOBAL
from app.models.enums import PerfilLogin
from app.models.execucao import ExecucaoMeta
from app.models.objetivo import Indicador, ObjetivoEstrategico, ObjetivoMeta
from app.models.pessoa import IndicadorPessoa
from app.models.planejamento import (
    Notificacao,
    PlanejamentoEstrategico,
    PlanejamentoGeralObjetivo,
)
from app.services.unidades import obter_unidade


def _id_unidade_usuario(user: AuthenticatedUser) -> int:
    return user.pessoa.id_unidade


def _filtro_planejamento_geral(user: AuthenticatedUser):
    """Expressão SQL do recorte visível. Visão global não restringe.

    Demais perfis só veem `planejamento_meta` da própria unidade
    (`id_unidade` = `pessoa.id_unidade`).
    """
    if user.perfil in VISAO_GLOBAL:
        return None
    return PlanejamentoGeralObjetivo.id_unidade == _id_unidade_usuario(user)


def aplicar_visibilidade_planejamento(
    stmt: Select, user: AuthenticatedUser
) -> Select:
    """Restringe um SELECT que já faz join com planejamento estratégico."""
    filtro = _filtro_planejamento_geral(user)
    if filtro is None:
        return stmt
    return stmt.where(filtro)


def subquery_objetivos_da_unidade(user: AuthenticatedUser):
    """IDs de objetivos com ao menos um planejamento_meta na unidade do usuário.

    Retorna `None` para visão global (sem filtro).
    """
    if user.perfil in VISAO_GLOBAL:
        return None
    return (
        select(PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo)
        .where(PlanejamentoGeralObjetivo.id_unidade == _id_unidade_usuario(user))
        .distinct()
    )


def aplicar_visibilidade_objetivo(stmt: Select, user: AuthenticatedUser) -> Select:
    """Filtra `ObjetivoEstrategico` pelo vínculo objetivo×unidade em planejamento_meta."""
    sub = subquery_objetivos_da_unidade(user)
    if sub is None:
        return stmt
    return stmt.where(ObjetivoEstrategico.id_objetivo.in_(sub))


def objetivo_visivel(db: Session, id_objetivo: int, user: AuthenticatedUser) -> bool:
    """True se o usuário pode ver o objetivo (visão global ou planejamento na unidade)."""
    if user.perfil in VISAO_GLOBAL:
        return True
    return (
        db.scalar(
            select(PlanejamentoGeralObjetivo.id_planejamento_meta).where(
                PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo == id_objetivo,
                PlanejamentoGeralObjetivo.id_unidade == _id_unidade_usuario(user),
            ).limit(1)
        )
        is not None
    )


def aplicar_visibilidade_meta(stmt: Select, user: AuthenticatedUser) -> Select:
    """Metas só de objetivos visíveis na unidade (exceto visão global)."""
    sub = subquery_objetivos_da_unidade(user)
    if sub is None:
        return stmt
    return stmt.where(ObjetivoMeta.id_objetivo.in_(sub))


def aplicar_visibilidade_indicador(stmt: Select, user: AuthenticatedUser) -> Select:
    """Indicadores só de metas de objetivos visíveis na unidade.

    Usa `IN` (não `EXISTS` em `ObjetivoMeta`) para não quebrar quando o
    endpoint já faz JOIN em `ObjetivoMeta` (ex.: filtro `id_pdi`) — o EXISTS
    auto-correlacionava e gerava InvalidRequestError → 503 no front.
    """
    sub = subquery_objetivos_da_unidade(user)
    if sub is None:
        return stmt
    return stmt.where(
        Indicador.id_meta.in_(
            select(ObjetivoMeta.id_meta).where(ObjetivoMeta.id_objetivo.in_(sub))
        )
    )


def enxerga_planejamento_geral(
    row: PlanejamentoGeralObjetivo, user: AuthenticatedUser
) -> bool:
    """True se o perfil pode ver este recorte de planejamento."""
    if user.perfil in VISAO_GLOBAL:
        return True
    return row.id_unidade == _id_unidade_usuario(user)


def pode_lancar(
    db: Session,
    row: PlanejamentoGeralObjetivo,
    meta: ObjetivoMeta,
    user: AuthenticatedUser,
) -> bool:
    """Quem lança andamento: visão global, gestor da unidade ou responsável da meta (na unidade)."""
    if user.perfil == PerfilLogin.CONSULTA:
        return False
    if not enxerga_planejamento_geral(row, user):
        return False
    if user.perfil in VISAO_GLOBAL or user.perfil == PerfilLogin.GESTOR_DE_UNIDADE:
        return True
    if row.planejamento is not None and row.planejamento.pessoa_id_pessoa == user.id_pessoa:
        return True
    vinculo = db.scalar(
        select(IndicadorPessoa.idindicador_pessoa)
        .join(Indicador, Indicador.id_indicador == IndicadorPessoa.indicadores_id_indicador)
        .where(
            Indicador.id_meta == meta.id_meta,
            IndicadorPessoa.pessoa_id_pessoa == user.id_pessoa,
        )
    )
    return vinculo is not None


def pode_escrever_planejamento(
    row: PlanejamentoGeralObjetivo, planejamento: PlanejamentoEstrategico, user: AuthenticatedUser
) -> bool:
    """Gestor de Unidade só altera a própria unidade ou o próprio planejamento."""
    if user.perfil in VISAO_GLOBAL:
        return True
    if user.perfil != PerfilLogin.GESTOR_DE_UNIDADE:
        return False
    if planejamento.pessoa_id_pessoa == user.id_pessoa:
        return True
    return row.id_unidade == _id_unidade_usuario(user)


def unidade_para_gravar(
    db: Session, user: AuthenticatedUser, informada: int | None
) -> int:
    """Resolve a unidade a gravar. Gestor de Unidade fica preso à própria."""
    if user.perfil == PerfilLogin.GESTOR_DE_UNIDADE:
        obter_unidade(db, user.pessoa.id_unidade)
        return user.pessoa.id_unidade
    if informada is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Informe a unidade do planejamento (órgão cadastrado).",
            },
        )
    obter_unidade(db, informada)
    return informada


def execucao_visivel(db: Session, execucao: ExecucaoMeta, user: AuthenticatedUser) -> bool:
    """Leitura da execução: visão global ou mesma unidade do planejamento_meta."""
    if user.perfil in VISAO_GLOBAL:
        return True
    planejamento = execucao.planejamento_geral
    if planejamento is None:
        planejamento = db.get(
            PlanejamentoGeralObjetivo, execucao.pessoa_meta_id_pessoa_meta
        )
    if planejamento is None:
        return False
    return planejamento.id_unidade == _id_unidade_usuario(user)


def notificacao_visivel(nota: Notificacao, user: AuthenticatedUser) -> bool:
    """Notificação segue o mesmo recorte do planejamento do objetivo."""
    planejamento = nota.planejamento_geral
    if planejamento is None:
        return False
    if user.perfil in VISAO_GLOBAL:
        return True
    return planejamento.id_unidade == _id_unidade_usuario(user)
