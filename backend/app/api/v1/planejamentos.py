"""Planejamento estratégico e o andamento por objetivo."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.api.paginacao import Limit, Offset
from app.core.rbac import PLANEJAMENTO_ESCRITA, TODOS, VISAO_GLOBAL
from app.models.enums import Consecucao, PerfilLogin
from app.models.execucao import ExecucaoMeta, ExecucaoMetaIndicador, PessoaMetaIndicador
from app.models.objetivo import ObjetivoEstrategico
from app.models.pessoa import Pessoa
from app.models.planejamento import Notificacao, PlanejamentoEstrategico, PlanejamentoGeralObjetivo
from app.schemas.common import Page
from app.schemas.planejamento import (
    PlanejamentoCreate,
    PlanejamentoGeralCreate,
    PlanejamentoGeralOut,
    PlanejamentoGeralUpdate,
    PlanejamentoObjetivoResumoOut,
    PlanejamentoObjetivoSalvar,
    PlanejamentoObjetivoSalvarLote,
    PlanejamentoOut,
    PlanejamentoUpdate,
)
from app.services.escopo import (
    aplicar_visibilidade_planejamento,
    pode_escrever_planejamento,
    unidade_para_gravar,
)
from app.services.recalculo import (
    marcar_override_planejamento,
    media_metas_objetivo,
    nome_pessoa,
    percentuais_iguais,
    recalcular_planejamento,
)
from app.services.unidades import nome_publico

router = APIRouter(prefix="/planejamentos", tags=["planejamento"])


def _nome_unidade(db, id_unidade: int | None) -> str | None:
    if id_unidade is None:
        return None
    pessoa = db.scalar(
        select(Pessoa)
        .where(Pessoa.id_pessoa == id_unidade)
        .options(selectinload(Pessoa.juridica))
    )
    if pessoa is None:
        return f"#{id_unidade}"
    return nome_publico(pessoa)


def _para_geral(db, row: PlanejamentoGeralObjetivo) -> PlanejamentoGeralOut:
    codigo = row.objetivo.codigo if row.objetivo is not None else None
    automatico = media_metas_objetivo(db, row.objetivos_estrategicos_id_objetivo)
    manual = bool(row.percentual_manual)
    return PlanejamentoGeralOut(
        id_planejamento_meta=row.id_planejamento_meta,
        planejamento_idplanejamento=row.planejamento_idplanejamento,
        objetivos_estrategicos_id_objetivo=row.objetivos_estrategicos_id_objetivo,
        prazo_final=int(row.prazo_final),
        id_unidade=row.id_unidade,
        nome_unidade=_nome_unidade(db, row.id_unidade),
        percentual_andamento=row.percentual_andamento,
        percentual_automatico=automatico,
        percentual_manual=manual,
        percentual_manual_por=row.percentual_manual_por if manual else None,
        percentual_manual_por_nome=(
            nome_pessoa(db, row.percentual_manual_por) if manual else None
        ),
        percentual_manual_em=row.percentual_manual_em if manual else None,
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


def _carregar_planejamento(db, idplanejamento: int) -> PlanejamentoEstrategico:
    row = db.get(PlanejamentoEstrategico, idplanejamento)
    if row is None:
        nao_encontrado("Planejamento não encontrado.")
    return row


def _pode_gerir_planejamento(user: AuthenticatedUser, row: PlanejamentoEstrategico) -> bool:
    if user.perfil in VISAO_GLOBAL:
        return True
    return (
        user.perfil == PerfilLogin.GESTOR_DE_UNIDADE
        and row.pessoa_id_pessoa == user.id_pessoa
    )


def _apagar_dependencias(db, idplanejamento: int) -> None:
    """Remove filhos antes do planejamento (FKs do dump são ON DELETE NO ACTION)."""
    gerais = list(
        db.scalars(
            select(PlanejamentoGeralObjetivo).where(
                PlanejamentoGeralObjetivo.planejamento_idplanejamento == idplanejamento
            )
        ).all()
    )
    for geral in gerais:
        ids_exec = list(
            db.scalars(
                select(ExecucaoMeta.meta_indicadorcol).where(
                    ExecucaoMeta.pessoa_meta_id_pessoa_meta == geral.id_planejamento_meta
                )
            ).all()
        )
        if ids_exec:
            db.execute(
                delete(ExecucaoMetaIndicador).where(
                    ExecucaoMetaIndicador.execucao_meta_meta_indicadorcol.in_(ids_exec)
                )
            )
            db.execute(
                delete(PessoaMetaIndicador).where(
                    PessoaMetaIndicador.meta_indicador_meta_indicadorcol.in_(ids_exec)
                )
            )
            db.execute(delete(ExecucaoMeta).where(ExecucaoMeta.meta_indicadorcol.in_(ids_exec)))
        db.execute(
            delete(Notificacao).where(
                Notificacao.planejamento_meta_id_planejamento_meta == geral.id_planejamento_meta
            )
        )
        db.delete(geral)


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
    row = PlanejamentoEstrategico(
        pessoa_id_pessoa=pessoa_id,
        nome=payload.nome.strip(),
        descricao=(payload.descricao.strip() if payload.descricao else None),
        data_lancamento=datetime.now(),
    )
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
    id_objetivo: int | None = None,
    id_unidade: int | None = None,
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
    if id_objetivo is not None:
        stmt = stmt.where(
            PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo == id_objetivo
        )
    if id_unidade is not None:
        stmt = stmt.where(PlanejamentoGeralObjetivo.id_unidade == id_unidade)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(
        stmt.order_by(PlanejamentoGeralObjetivo.id_planejamento_meta.desc())
        .offset(offset)
        .limit(limit)
    ).all()
    return Page(
        items=[_para_geral(db, row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


def _obter_ou_criar_planejamento_pessoa(
    db, user: AuthenticatedUser
) -> PlanejamentoEstrategico:
    """Reusa o planejamento mais recente da pessoa ou abre um novo ciclo."""
    existente = db.scalar(
        select(PlanejamentoEstrategico)
        .where(PlanejamentoEstrategico.pessoa_id_pessoa == user.id_pessoa)
        .order_by(PlanejamentoEstrategico.idplanejamento.desc())
        .limit(1)
    )
    if existente is not None:
        return existente
    row = PlanejamentoEstrategico(
        pessoa_id_pessoa=user.id_pessoa,
        nome="Monitoramento PDI",
        descricao=None,
        data_lancamento=datetime.now(),
    )
    db.add(row)
    db.flush()
    return row


def _upsert_unidade_objetivo(
    db,
    user: AuthenticatedUser,
    *,
    id_objetivo: int,
    id_unidade: int,
    prazo_final: int,
    percentual_andamento,
    consecucao: Consecucao | None,
) -> PlanejamentoGeralObjetivo:
    """Cria ou atualiza o planejamento_meta de um par objetivo×unidade."""
    automatico = media_metas_objetivo(db, id_objetivo)
    percentual = percentual_andamento if percentual_andamento is not None else automatico
    consecucao_final = consecucao or (
        Consecucao.CONCLUIDA if automatico >= 100 else Consecucao.NAO_CONCLUIDA
    )

    stmt = (
        select(PlanejamentoGeralObjetivo)
        .join(PlanejamentoGeralObjetivo.planejamento)
        .where(
            PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo == id_objetivo,
            PlanejamentoGeralObjetivo.id_unidade == id_unidade,
        )
        .options(
            selectinload(PlanejamentoGeralObjetivo.planejamento),
            selectinload(PlanejamentoGeralObjetivo.objetivo),
        )
        .order_by(PlanejamentoGeralObjetivo.id_planejamento_meta.desc())
    )
    stmt = aplicar_visibilidade_planejamento(stmt, user)
    existente = db.scalar(stmt)

    if existente is not None:
        if existente.planejamento is None or not pode_escrever_planejamento(
            existente, existente.planejamento, user
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "FORBIDDEN", "message": "Acesso negado para este planejamento."},
            )
        existente.prazo_final = prazo_final
        existente.consecucao = consecucao_final
        existente.id_unidade = id_unidade
        if percentuais_iguais(percentual, automatico):
            existente.percentual_andamento = automatico
            existente.percentual_manual = 0
            existente.percentual_manual_por = None
            existente.percentual_manual_em = None
        else:
            marcar_override_planejamento(
                existente, percentual=percentual, id_pessoa=user.id_pessoa
            )
        return existente

    planejamento = _obter_ou_criar_planejamento_pessoa(db, user)
    row = PlanejamentoGeralObjetivo(
        planejamento_idplanejamento=planejamento.idplanejamento,
        objetivos_estrategicos_id_objetivo=id_objetivo,
        prazo_final=prazo_final,
        percentual_andamento=automatico,
        consecucao=consecucao_final,
        id_unidade=id_unidade,
        data_lancamento=datetime.now(),
    )
    if not percentuais_iguais(percentual, automatico):
        marcar_override_planejamento(row, percentual=percentual, id_pessoa=user.id_pessoa)
    db.add(row)
    db.flush()
    return row


@router.get(
    "/objetivos/resumo/{id_objetivo}",
    response_model=PlanejamentoObjetivoResumoOut,
    summary="Resumo do planejamento do objetivo (todas as unidades)",
)
def resumo_por_objetivo(
    id_objetivo: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> PlanejamentoObjetivoResumoOut:
    """Média automática do objetivo + lista de planejamento_meta por unidade.

    Não exige `id_unidade`. A média vem das metas/indicadores mesmo sem vínculos.
    """
    objetivo = db.get(ObjetivoEstrategico, id_objetivo)
    if objetivo is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    automatico = media_metas_objetivo(db, id_objetivo)
    stmt = (
        select(PlanejamentoGeralObjetivo)
        .join(PlanejamentoGeralObjetivo.planejamento)
        .where(PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo == id_objetivo)
        .options(
            selectinload(PlanejamentoGeralObjetivo.objetivo),
            selectinload(PlanejamentoGeralObjetivo.planejamento),
        )
        .order_by(PlanejamentoGeralObjetivo.id_unidade.asc())
    )
    stmt = aplicar_visibilidade_planejamento(stmt, user)
    rows = db.scalars(stmt).all()
    return PlanejamentoObjetivoResumoOut(
        id_objetivo=id_objetivo,
        codigo_objetivo=objetivo.codigo,
        percentual_automatico=automatico,
        itens=[_para_geral(db, row) for row in rows],
    )


@router.put(
    "/objetivos/salvar-lote",
    response_model=PlanejamentoObjetivoResumoOut,
    summary="Vincular várias unidades ao objetivo",
)
def salvar_lote(
    payload: PlanejamentoObjetivoSalvarLote,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> PlanejamentoObjetivoResumoOut:
    """Cria/atualiza um `planejamento_meta` por unidade informada."""
    if db.get(ObjetivoEstrategico, payload.objetivos_estrategicos_id_objetivo) is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    for item in payload.itens:
        id_unidade = unidade_para_gravar(db, user, item.id_unidade)
        _upsert_unidade_objetivo(
            db,
            user,
            id_objetivo=payload.objetivos_estrategicos_id_objetivo,
            id_unidade=id_unidade,
            prazo_final=item.prazo_final,
            percentual_andamento=item.percentual_andamento,
            consecucao=item.consecucao,
        )
    db.commit()
    return resumo_por_objetivo(payload.objetivos_estrategicos_id_objetivo, db, user)


@router.put(
    "/objetivos/salvar",
    response_model=PlanejamentoGeralOut,
    summary="Salvar planejamento do objetivo (cria ou atualiza)",
)
def salvar_por_objetivo(
    payload: PlanejamentoObjetivoSalvar,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> PlanejamentoGeralOut:
    """Modal da tela Objetivos: grava `planejamento_meta` de uma unidade."""
    if db.get(ObjetivoEstrategico, payload.objetivos_estrategicos_id_objetivo) is None:
        nao_encontrado("Objetivo estratégico não encontrado.")
    id_unidade = unidade_para_gravar(db, user, payload.id_unidade)
    row = _upsert_unidade_objetivo(
        db,
        user,
        id_objetivo=payload.objetivos_estrategicos_id_objetivo,
        id_unidade=id_unidade,
        prazo_final=payload.prazo_final,
        percentual_andamento=payload.percentual_andamento,
        consecucao=payload.consecucao,
    )
    db.commit()
    return _para_geral(db, _carregar_geral(db, row.id_planejamento_meta))


@router.post(
    "/objetivos/{id_planejamento_meta}/recalcular",
    response_model=PlanejamentoGeralOut,
    summary="Recalcular percentual automático do planejamento",
)
def recalcular_geral(
    id_planejamento_meta: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> PlanejamentoGeralOut:
    """Remove override manual e grava a média das metas/indicadores."""
    row = _carregar_geral(db, id_planejamento_meta)
    if row.planejamento is None or not pode_escrever_planejamento(row, row.planejamento, user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Acesso negado para este planejamento."},
        )
    recalcular_planejamento(db, row, forcar=True)
    db.commit()
    return _para_geral(db, _carregar_geral(db, id_planejamento_meta))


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
    id_unidade = unidade_para_gravar(db, user, payload.id_unidade)
    duplicado = db.scalar(
        select(PlanejamentoGeralObjetivo.id_planejamento_meta).where(
            PlanejamentoGeralObjetivo.planejamento_idplanejamento
            == payload.planejamento_idplanejamento,
            PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo
            == payload.objetivos_estrategicos_id_objetivo,
            PlanejamentoGeralObjetivo.id_unidade == id_unidade,
        )
    )
    if duplicado is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "INTEGRITY_ERROR",
                "message": "Já existe acompanhamento deste objetivo para esta unidade neste planejamento.",
            },
        )
    automatico = media_metas_objetivo(db, payload.objetivos_estrategicos_id_objetivo)
    row = PlanejamentoGeralObjetivo(
        planejamento_idplanejamento=payload.planejamento_idplanejamento,
        objetivos_estrategicos_id_objetivo=payload.objetivos_estrategicos_id_objetivo,
        prazo_final=payload.prazo_final,
        percentual_andamento=automatico,
        consecucao=payload.consecucao,
        id_unidade=id_unidade,
        data_lancamento=datetime.now(),
    )
    if not percentuais_iguais(payload.percentual_andamento, automatico):
        marcar_override_planejamento(
            row,
            percentual=payload.percentual_andamento,
            id_pessoa=user.id_pessoa,
        )
    db.add(row)
    db.commit()
    return _para_geral(db, _carregar_geral(db, row.id_planejamento_meta))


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
        dados["id_unidade"] = unidade_para_gravar(db, user, dados["id_unidade"])
        conflito = db.scalar(
            select(PlanejamentoGeralObjetivo.id_planejamento_meta).where(
                PlanejamentoGeralObjetivo.planejamento_idplanejamento
                == row.planejamento_idplanejamento,
                PlanejamentoGeralObjetivo.objetivos_estrategicos_id_objetivo
                == row.objetivos_estrategicos_id_objetivo,
                PlanejamentoGeralObjetivo.id_unidade == dados["id_unidade"],
                PlanejamentoGeralObjetivo.id_planejamento_meta != row.id_planejamento_meta,
            )
        )
        if conflito is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "INTEGRITY_ERROR",
                    "message": "Já existe acompanhamento deste objetivo para esta unidade neste planejamento.",
                },
            )
    percentual_enviado = dados.pop("percentual_andamento", None)
    for campo, valor in dados.items():
        setattr(row, campo, valor)
    if percentual_enviado is not None:
        automatico = media_metas_objetivo(db, row.objetivos_estrategicos_id_objetivo)
        if percentuais_iguais(percentual_enviado, automatico):
            row.percentual_andamento = automatico
            row.percentual_manual = 0
            row.percentual_manual_por = None
            row.percentual_manual_em = None
        else:
            marcar_override_planejamento(
                row, percentual=percentual_enviado, id_pessoa=user.id_pessoa
            )
    db.commit()
    return _para_geral(db, _carregar_geral(db, id_planejamento_meta))


@router.patch(
    "/{idplanejamento}",
    response_model=PlanejamentoOut,
    summary="Editar nome e descrição",
)
def atualizar(
    idplanejamento: int,
    payload: PlanejamentoUpdate,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> PlanejamentoOut:
    """Altera título e descrição do ciclo de monitoramento."""
    row = _carregar_planejamento(db, idplanejamento)
    if not _pode_gerir_planejamento(user, row):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Acesso negado para este planejamento."},
        )
    dados = payload.model_dump(exclude_unset=True)
    if "nome" in dados and dados["nome"] is not None:
        row.nome = dados["nome"].strip()
    if "descricao" in dados:
        texto = dados["descricao"]
        row.descricao = texto.strip() if isinstance(texto, str) and texto.strip() else None
    db.commit()
    db.refresh(row)
    return PlanejamentoOut.model_validate(row)


@router.delete(
    "/{idplanejamento}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir planejamento",
)
def excluir(
    idplanejamento: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*PLANEJAMENTO_ESCRITA)),
) -> Response:
    """Remove o planejamento e os andamentos/execuções vinculados."""
    row = _carregar_planejamento(db, idplanejamento)
    if not _pode_gerir_planejamento(user, row):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "FORBIDDEN", "message": "Acesso negado para este planejamento."},
        )
    _apagar_dependencias(db, idplanejamento)
    db.delete(row)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
