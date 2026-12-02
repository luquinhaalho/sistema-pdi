"""Lançamento de andamento da meta, evidências e notificação."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import AuthenticatedUser
from app.models.execucao import ExecucaoMeta, ExecucaoMetaIndicador, PessoaMetaIndicador
from app.models.objetivo import Indicador, ObjetivoMeta
from app.models.planejamento import Notificacao, PlanejamentoGeralObjetivo
from app.schemas.catalogo import IndicadorAndamentoIn
from app.schemas.execucao import ExecucaoIndicadorOut, ExecucaoOut
from app.services.arquivos import remover_arquivo, salvar_evidencia
from app.services.escopo import pode_lancar
from app.services.recalculo import recalcular_apos_lancamento


def _nao_encontrado(mensagem: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"code": "NOT_FOUND", "message": mensagem},
    )


def _para_saida(execucao: ExecucaoMeta) -> ExecucaoOut:
    return ExecucaoOut(
        meta_indicadorcol=execucao.meta_indicadorcol,
        pessoa_meta_id_pessoa_meta=execucao.pessoa_meta_id_pessoa_meta,
        objetivo_metas_id_meta=execucao.objetivo_metas_id_meta,
        percentual_de_andamento=execucao.percentual_de_andamento,
        Id_meta_indicador=execucao.Id_meta_indicador,
        comprovante_path=execucao.comprovante_path,
        anexo_path=execucao.anexo_path,
        data_lancamento=execucao.data_lancamento,
        indicadores=[
            ExecucaoIndicadorOut.model_validate(item)
            for item in execucao.indicadores_execucao
        ],
    )


def lancar_andamento(
    db: Session,
    user: AuthenticatedUser,
    *,
    id_planejamento_meta: int,
    id_meta: int,
    percentual: Decimal,
    indicadores: list[IndicadorAndamentoIn],
    comprovante: UploadFile | None,
    anexo: UploadFile | None,
) -> ExecucaoOut:
    """Grava `execucao_meta`, recalcula % da meta/planejamento e avisa.

    Consulta não chega aqui (a rota bloqueia). Quem lança precisa enxergar
    o planejamento. Evidências são opcionais para reduzir cliques.
    O % do planejamento NÃO recebe o valor isolado deste lançamento — usa a
    média das metas/indicadores (respeitando override manual).
    """
    planejamento = db.scalar(
        select(PlanejamentoGeralObjetivo)
        .where(PlanejamentoGeralObjetivo.id_planejamento_meta == id_planejamento_meta)
        .options(selectinload(PlanejamentoGeralObjetivo.planejamento))
    )
    if planejamento is None or planejamento.planejamento is None:
        raise _nao_encontrado("Planejamento do objetivo não encontrado.")

    meta = db.get(ObjetivoMeta, id_meta)
    if meta is None:
        raise _nao_encontrado("Meta não encontrada.")
    if meta.id_objetivo != planejamento.objetivos_estrategicos_id_objetivo:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "META_FORA_DO_OBJETIVO",
                "message": "A meta não pertence ao objetivo deste planejamento.",
            },
        )
    if not pode_lancar(db, planejamento, meta, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "FORBIDDEN",
                "message": "Você não pode lançar andamento neste planejamento.",
            },
        )

    ids = [item.id_indicador for item in indicadores]
    encontrados: dict[int, Indicador] = {}
    if ids:
        rows = db.scalars(select(Indicador).where(Indicador.id_indicador.in_(ids))).all()
        encontrados = {row.id_indicador: row for row in rows}
        for item in indicadores:
            indicador = encontrados.get(item.id_indicador)
            if indicador is None or indicador.id_meta != meta.id_meta:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "code": "INDICADOR_INVALIDO",
                        "message": "Indicador inexistente ou de outra meta.",
                    },
                )

    comprovante_path = None
    anexo_path = None
    try:
        if comprovante is not None and comprovante.filename:
            comprovante_path = salvar_evidencia(comprovante, subpasta="evidencias")
        if anexo is not None and anexo.filename:
            anexo_path = salvar_evidencia(anexo, subpasta="evidencias")

        agora = datetime.now()
        execucao = ExecucaoMeta(
            pessoa_meta_id_pessoa_meta=planejamento.id_planejamento_meta,
            percentual_de_andamento=percentual,
            Id_meta_indicador=meta.codigo[:45],
            comprovante_path=comprovante_path,
            anexo_path=anexo_path,
            objetivo_metas_id_meta=meta.id_meta,
            data_lancamento=agora,
        )
        db.add(execucao)
        db.flush()

        db.add(
            PessoaMetaIndicador(
                meta_indicador_meta_indicadorcol=execucao.meta_indicadorcol,
                pessoa_id_pessoa=user.id_pessoa,
                data_lancamento=agora,
            )
        )
        for item in indicadores:
            db.add(
                ExecucaoMetaIndicador(
                    indicadores_id_indicador=item.id_indicador,
                    execucao_meta_meta_indicadorcol=execucao.meta_indicadorcol,
                    percentual_de_andamento=item.percentual_de_andamento,
                    data_lancamento=agora,
                )
            )
        # Precisa estar no banco antes do SELECT do recálculo (média por indicador).
        db.flush()

        media_obj = recalcular_apos_lancamento(
            db, id_meta=meta.id_meta, planejamento=planejamento
        )
        db.add(
            Notificacao(
                mensagem=(
                    f"Andamento da meta {meta.codigo} lançado ({percentual}%). "
                    f"Planejamento do objetivo em {media_obj}%."
                ),
                lida=0,
                link=f"/execucoes/{execucao.meta_indicadorcol}",
                data_criacao=agora,
                planejamento_meta_id_planejamento_meta=planejamento.id_planejamento_meta,
                data_lancamento=agora,
            )
        )
        db.commit()
        db.refresh(execucao)
        execucao.indicadores_execucao  # garante carga após refresh
        carregada = db.scalar(
            select(ExecucaoMeta)
            .where(ExecucaoMeta.meta_indicadorcol == execucao.meta_indicadorcol)
            .options(selectinload(ExecucaoMeta.indicadores_execucao))
        )
        return _para_saida(carregada or execucao)
    except HTTPException:
        db.rollback()
        remover_arquivo(comprovante_path)
        remover_arquivo(anexo_path)
        raise
    except Exception:
        db.rollback()
        remover_arquivo(comprovante_path)
        remover_arquivo(anexo_path)
        raise


def atualizar_percentual_execucao(
    db: Session,
    user: AuthenticatedUser,
    execucao: ExecucaoMeta,
    *,
    percentual: Decimal,
) -> ExecucaoOut:
    """Atualiza o percentual do lançamento e recalcula meta/planejamento."""
    planejamento = execucao.planejamento_geral
    if planejamento is None:
        planejamento = db.scalar(
            select(PlanejamentoGeralObjetivo).where(
                PlanejamentoGeralObjetivo.id_planejamento_meta
                == execucao.pessoa_meta_id_pessoa_meta
            )
        )
    if planejamento is None:
        raise _nao_encontrado("Planejamento do objetivo não encontrado.")
    meta = db.get(ObjetivoMeta, execucao.objetivo_metas_id_meta)
    if meta is None:
        raise _nao_encontrado("Meta não encontrada.")
    if not pode_lancar(db, planejamento, meta, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "FORBIDDEN",
                "message": "Você não pode editar andamento neste planejamento.",
            },
        )

    execucao.percentual_de_andamento = percentual
    for item in execucao.indicadores_execucao:
        item.percentual_de_andamento = percentual
    db.flush()
    recalcular_apos_lancamento(
        db, id_meta=meta.id_meta, planejamento=planejamento
    )
    db.add(execucao)
    db.add(planejamento)
    db.commit()
    carregada = db.scalar(
        select(ExecucaoMeta)
        .where(ExecucaoMeta.meta_indicadorcol == execucao.meta_indicadorcol)
        .options(selectinload(ExecucaoMeta.indicadores_execucao))
    )
    return _para_saida(carregada or execucao)


def atualizar_execucao_completa(
    db: Session,
    user: AuthenticatedUser,
    execucao: ExecucaoMeta,
    *,
    id_planejamento_meta: int,
    id_meta: int,
    percentual: Decimal,
    indicadores: list[IndicadorAndamentoIn],
    anexo: UploadFile | None,
) -> ExecucaoOut:
    """Administrador altera objetivo/meta/indicador/percentual/anexo do lançamento."""
    planejamento = db.scalar(
        select(PlanejamentoGeralObjetivo)
        .where(PlanejamentoGeralObjetivo.id_planejamento_meta == id_planejamento_meta)
        .options(selectinload(PlanejamentoGeralObjetivo.planejamento))
    )
    if planejamento is None:
        raise _nao_encontrado("Planejamento do objetivo não encontrado.")

    meta = db.get(ObjetivoMeta, id_meta)
    if meta is None:
        raise _nao_encontrado("Meta não encontrada.")
    if meta.id_objetivo != planejamento.objetivos_estrategicos_id_objetivo:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "META_FORA_DO_OBJETIVO",
                "message": "A meta não pertence ao objetivo deste planejamento.",
            },
        )

    ids = [item.id_indicador for item in indicadores]
    if ids:
        rows = db.scalars(select(Indicador).where(Indicador.id_indicador.in_(ids))).all()
        encontrados = {row.id_indicador: row for row in rows}
        for item in indicadores:
            indicador = encontrados.get(item.id_indicador)
            if indicador is None or indicador.id_meta != meta.id_meta:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "code": "INDICADOR_INVALIDO",
                        "message": "Indicador inexistente ou de outra meta.",
                    },
                )

    anexo_antigo = execucao.anexo_path
    anexo_novo: str | None = None
    try:
        if anexo is not None and anexo.filename:
            anexo_novo = salvar_evidencia(anexo, subpasta="evidencias")

        execucao.pessoa_meta_id_pessoa_meta = planejamento.id_planejamento_meta
        execucao.objetivo_metas_id_meta = meta.id_meta
        execucao.percentual_de_andamento = percentual
        execucao.Id_meta_indicador = meta.codigo[:45]
        if anexo_novo:
            execucao.anexo_path = anexo_novo

        db.execute(
            delete(ExecucaoMetaIndicador).where(
                ExecucaoMetaIndicador.execucao_meta_meta_indicadorcol
                == execucao.meta_indicadorcol
            )
        )
        agora = datetime.now()
        for item in indicadores:
            db.add(
                ExecucaoMetaIndicador(
                    indicadores_id_indicador=item.id_indicador,
                    execucao_meta_meta_indicadorcol=execucao.meta_indicadorcol,
                    percentual_de_andamento=item.percentual_de_andamento,
                    data_lancamento=agora,
                )
            )
        db.flush()

        recalcular_apos_lancamento(
            db, id_meta=meta.id_meta, planejamento=planejamento
        )

        db.add(execucao)
        db.add(planejamento)
        db.commit()
        if anexo_novo and anexo_antigo and anexo_novo != anexo_antigo:
            remover_arquivo(anexo_antigo)

        carregada = db.scalar(
            select(ExecucaoMeta)
            .where(ExecucaoMeta.meta_indicadorcol == execucao.meta_indicadorcol)
            .options(selectinload(ExecucaoMeta.indicadores_execucao))
        )
        return _para_saida(carregada or execucao)
    except HTTPException:
        db.rollback()
        remover_arquivo(anexo_novo)
        raise
    except Exception:
        db.rollback()
        remover_arquivo(anexo_novo)
        raise


def excluir_execucao(db: Session, execucao: ExecucaoMeta) -> None:
    """Remove o lançamento, vínculos e arquivos; recalcula meta/planejamento."""
    id_exec = execucao.meta_indicadorcol
    id_meta = execucao.objetivo_metas_id_meta
    id_planejamento_meta = execucao.pessoa_meta_id_pessoa_meta
    comprovante = execucao.comprovante_path
    anexo = execucao.anexo_path
    db.execute(
        delete(ExecucaoMetaIndicador).where(
            ExecucaoMetaIndicador.execucao_meta_meta_indicadorcol == id_exec
        )
    )
    db.execute(
        delete(PessoaMetaIndicador).where(
            PessoaMetaIndicador.meta_indicador_meta_indicadorcol == id_exec
        )
    )
    db.execute(delete(ExecucaoMeta).where(ExecucaoMeta.meta_indicadorcol == id_exec))
    planejamento = db.get(PlanejamentoGeralObjetivo, id_planejamento_meta)
    if planejamento is not None:
        recalcular_apos_lancamento(db, id_meta=id_meta, planejamento=planejamento)
    db.commit()
    remover_arquivo(comprovante)
    remover_arquivo(anexo)
