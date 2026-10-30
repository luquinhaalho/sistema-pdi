"""Recálculo de percentual de meta e de planejamento_meta.

Regras (espelhadas em database/alter_percentual_manual.sql):
- Meta: média do % mais recente por indicador em execucao_meta_indicador.
  Indicador sem lançamento com percentual → 0.
  Meta sem indicadores → None (omitida da média do planejamento).
- Planejamento: média dos % efetivos das metas do objetivo
  (override manual da meta, se houver; senão a média dos indicadores).
- percentual_manual=1 impede sobrescrever o valor gravado.
- Consecução: média >= 100 → Concluída; < 100 e estava Concluída → Não concluída.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import Consecucao
from app.models.execucao import ExecucaoMetaIndicador
from app.models.objetivo import Indicador, ObjetivoMeta
from app.models.pessoa import Pessoa
from app.models.planejamento import PlanejamentoGeralObjetivo

_Q = Decimal("0.01")
_ZERO = Decimal("0.00")


def _quant(valor: Decimal | float | int | None) -> Decimal:
    if valor is None:
        return _ZERO
    return Decimal(valor).quantize(_Q, rounding=ROUND_HALF_UP)


def percentuais_iguais(a: Decimal, b: Decimal) -> bool:
    return _quant(a) == _quant(b)


def nome_pessoa(db: Session, id_pessoa: int | None) -> str | None:
    if id_pessoa is None:
        return None
    pessoa = db.get(Pessoa, id_pessoa)
    if pessoa is None:
        return None
    return pessoa.nome or pessoa.email or f"#{id_pessoa}"


def media_indicadores_meta(db: Session, id_meta: int) -> Decimal | None:
    """Média do % mais recente por indicador. Sem indicadores → None (omitir)."""
    indicadores = db.scalars(
        select(Indicador.id_indicador).where(Indicador.id_meta == id_meta)
    ).all()
    if not indicadores:
        return None

    total = _ZERO
    for id_indicador in indicadores:
        ultimo = db.scalar(
            select(ExecucaoMetaIndicador)
            .where(ExecucaoMetaIndicador.indicadores_id_indicador == id_indicador)
            .order_by(
                ExecucaoMetaIndicador.data_lancamento.desc(),
                ExecucaoMetaIndicador.idexecucao_meta_indicador.desc(),
            )
            .limit(1)
        )
        if ultimo is None or ultimo.percentual_de_andamento is None:
            total += _ZERO
        else:
            total += _quant(ultimo.percentual_de_andamento)
    return _quant(total / Decimal(len(indicadores)))


def percentual_efetivo_meta(meta: ObjetivoMeta, automatico: Decimal | None) -> Decimal | None:
    """Valor que entra na média do planejamento; None = omitir."""
    if meta.percentual_manual:
        if meta.percentual_andamento is None:
            return None
        return _quant(meta.percentual_andamento)
    return automatico


def media_metas_objetivo(db: Session, id_objetivo: int) -> Decimal:
    """Média dos % efetivos das metas; metas sem indicadores (e sem override) omitidas."""
    metas = db.scalars(
        select(ObjetivoMeta).where(ObjetivoMeta.id_objetivo == id_objetivo)
    ).all()
    valores: list[Decimal] = []
    for meta in metas:
        automatico = media_indicadores_meta(db, meta.id_meta)
        efetivo = percentual_efetivo_meta(meta, automatico)
        if efetivo is not None:
            valores.append(efetivo)
    if not valores:
        return _ZERO
    return _quant(sum(valores, _ZERO) / Decimal(len(valores)))


def _aplicar_consecucao(planejamento: PlanejamentoGeralObjetivo, media: Decimal) -> None:
    if media >= Decimal("100"):
        planejamento.consecucao = Consecucao.CONCLUIDA
    elif planejamento.consecucao == Consecucao.CONCLUIDA:
        planejamento.consecucao = Consecucao.NAO_CONCLUIDA


def limpar_override_meta(meta: ObjetivoMeta) -> None:
    meta.percentual_manual = 0
    meta.percentual_manual_por = None
    meta.percentual_manual_em = None


def limpar_override_planejamento(planejamento: PlanejamentoGeralObjetivo) -> None:
    planejamento.percentual_manual = 0
    planejamento.percentual_manual_por = None
    planejamento.percentual_manual_em = None


def marcar_override_meta(
    meta: ObjetivoMeta, *, percentual: Decimal, id_pessoa: int
) -> None:
    meta.percentual_andamento = _quant(percentual)
    meta.percentual_manual = 1
    meta.percentual_manual_por = id_pessoa
    meta.percentual_manual_em = datetime.now()


def marcar_override_planejamento(
    planejamento: PlanejamentoGeralObjetivo, *, percentual: Decimal, id_pessoa: int
) -> None:
    planejamento.percentual_andamento = _quant(percentual)
    planejamento.percentual_manual = 1
    planejamento.percentual_manual_por = id_pessoa
    planejamento.percentual_manual_em = datetime.now()


def atualizar_meta_automatica(db: Session, meta: ObjetivoMeta, *, forcar: bool = False) -> Decimal | None:
    """Grava a média dos indicadores na meta se não houver override (ou se forçar)."""
    automatico = media_indicadores_meta(db, meta.id_meta)
    if forcar:
        limpar_override_meta(meta)
    if meta.percentual_manual and not forcar:
        return automatico
    meta.percentual_andamento = automatico
    return automatico


def recalcular_planejamento(
    db: Session,
    planejamento: PlanejamentoGeralObjetivo,
    *,
    forcar: bool = False,
) -> Decimal:
    """Atualiza metas do objetivo e o % do planejamento (respeitando overrides)."""
    metas = db.scalars(
        select(ObjetivoMeta).where(
            ObjetivoMeta.id_objetivo == planejamento.objetivos_estrategicos_id_objetivo
        )
    ).all()
    for meta in metas:
        atualizar_meta_automatica(db, meta, forcar=False)

    media = media_metas_objetivo(db, planejamento.objetivos_estrategicos_id_objetivo)
    if forcar:
        limpar_override_planejamento(planejamento)
    if planejamento.percentual_manual and not forcar:
        return media
    planejamento.percentual_andamento = media
    _aplicar_consecucao(planejamento, media)
    return media


def recalcular_apos_lancamento(
    db: Session,
    *,
    id_meta: int,
    planejamento: PlanejamentoGeralObjetivo,
) -> Decimal:
    """Após criar/editar/excluir execução: recalcula meta e planejamento vinculados."""
    meta = db.get(ObjetivoMeta, id_meta)
    if meta is not None:
        atualizar_meta_automatica(db, meta, forcar=False)
    return recalcular_planejamento(db, planejamento, forcar=False)
