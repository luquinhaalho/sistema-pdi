"""Regras de visibilidade de planejamento, execução e notificação."""

from __future__ import annotations

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session

from app.api.deps import AuthenticatedUser
from app.core.rbac import VISAO_GLOBAL
from app.models.enums import PerfilLogin
from app.models.execucao import ExecucaoMeta, PessoaMetaIndicador
from app.models.objetivo import Indicador, ObjetivoMeta
from app.models.pessoa import IndicadorPessoa
from app.models.planejamento import (
    Notificacao,
    PlanejamentoEstrategico,
    PlanejamentoGeralObjetivo,
)


def _filtro_planejamento_geral(user: AuthenticatedUser):
    """Expressão SQL do recorte visível. Visão global não restringe."""
    if user.perfil in VISAO_GLOBAL:
        return None
    proprio = PlanejamentoEstrategico.pessoa_id_pessoa == user.id_pessoa
    if user.perfil == PerfilLogin.GESTOR_DE_UNIDADE:
        return or_(
            proprio,
            PlanejamentoGeralObjetivo.id_unidade == user.pessoa.id_unidade,
        )
    return proprio


def aplicar_visibilidade_planejamento(
    stmt: Select, user: AuthenticatedUser
) -> Select:
    """Restringe um SELECT que já faz join com planejamento estratégico."""
    filtro = _filtro_planejamento_geral(user)
    if filtro is None:
        return stmt
    return stmt.where(filtro)


def enxerga_planejamento_geral(
    row: PlanejamentoGeralObjetivo, user: AuthenticatedUser
) -> bool:
    """True se o perfil pode ver este recorte de planejamento."""
    if user.perfil in VISAO_GLOBAL:
        return True
    dono = row.planejamento is not None and row.planejamento.pessoa_id_pessoa == user.id_pessoa
    if dono:
        return True
    return (
        user.perfil == PerfilLogin.GESTOR_DE_UNIDADE
        and row.id_unidade == user.pessoa.id_unidade
    )


def pode_lancar(
    db: Session,
    row: PlanejamentoGeralObjetivo,
    meta: ObjetivoMeta,
    user: AuthenticatedUser,
) -> bool:
    """Quem lança andamento: visão de escrita, dono, gestor da unidade ou responsável da meta."""
    if user.perfil in VISAO_GLOBAL or enxerga_planejamento_geral(row, user):
        if user.perfil == PerfilLogin.CONSULTA:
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
    return row.id_unidade == user.pessoa.id_unidade


def unidade_para_gravar(user: AuthenticatedUser, informada: int | None) -> int | None:
    """Gestor de Unidade não escolhe outra unidade: vale a da própria pessoa."""
    if user.perfil == PerfilLogin.GESTOR_DE_UNIDADE:
        return user.pessoa.id_unidade
    return informada


def execucao_visivel(db: Session, execucao: ExecucaoMeta, user: AuthenticatedUser) -> bool:
    """Leitura da execução: visão global, dono do planejamento, gestor da unidade ou autor."""
    if user.perfil in VISAO_GLOBAL:
        return True
    planejamento = execucao.planejamento_geral
    if planejamento is None:
        return False
    dono = planejamento.planejamento
    if dono is not None and dono.pessoa_id_pessoa == user.id_pessoa:
        return True
    if (
        user.perfil == PerfilLogin.GESTOR_DE_UNIDADE
        and planejamento.id_unidade == user.pessoa.id_unidade
    ):
        return True
    autor = db.scalar(
        select(PessoaMetaIndicador.idpessoa_meta_indicador).where(
            PessoaMetaIndicador.meta_indicador_meta_indicadorcol == execucao.meta_indicadorcol,
            PessoaMetaIndicador.pessoa_id_pessoa == user.id_pessoa,
        )
    )
    return autor is not None


def notificacao_visivel(nota: Notificacao, user: AuthenticatedUser) -> bool:
    """Notificação segue o mesmo recorte do planejamento do objetivo."""
    planejamento = nota.planejamento_geral
    if planejamento is None or planejamento.planejamento is None:
        return False
    if user.perfil in VISAO_GLOBAL:
        return True
    if planejamento.planejamento.pessoa_id_pessoa == user.id_pessoa:
        return True
    return (
        user.perfil == PerfilLogin.GESTOR_DE_UNIDADE
        and planejamento.id_unidade == user.pessoa.id_unidade
    )
