"""Lançamento de andamento da meta e download das evidências."""

import json
from decimal import Decimal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.api.http import nao_encontrado
from app.api.paginacao import Limit, Offset
from app.core.rbac import LANCAMENTO, TODOS
from app.models.enums import PerfilLogin
from app.models.execucao import ExecucaoMeta
from app.models.planejamento import PlanejamentoGeralObjetivo
from app.schemas.catalogo import IndicadorAndamentoIn
from app.schemas.common import Page
from app.schemas.execucao import ExecucaoIndicadorOut, ExecucaoOut, ExecucaoPercentualUpdate
from app.services.arquivos import caminho_seguro
from app.services.escopo import aplicar_visibilidade_planejamento, execucao_visivel
from app.services.lancamento import (
    atualizar_execucao_completa,
    atualizar_percentual_execucao,
    excluir_execucao,
    lancar_andamento,
)
from app.services.percentual_acesso import exigir_alterar_percentual, pode_alterar_percentual

router = APIRouter(prefix="/execucoes", tags=["execução"])
_indicadores_adapter = TypeAdapter(list[IndicadorAndamentoIn])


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
            ExecucaoIndicadorOut.model_validate(item) for item in execucao.indicadores_execucao
        ],
    )


def _carregar(db, id_execucao: int) -> ExecucaoMeta:
    row = db.scalar(
        select(ExecucaoMeta)
        .where(ExecucaoMeta.meta_indicadorcol == id_execucao)
        .options(
            selectinload(ExecucaoMeta.indicadores_execucao),
            selectinload(ExecucaoMeta.planejamento_geral).selectinload(
                PlanejamentoGeralObjetivo.planejamento
            ),
        )
    )
    if row is None:
        nao_encontrado("Lançamento não encontrado.")
    return row


@router.get("", response_model=Page[ExecucaoOut], summary="Listar lançamentos")
def listar(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
    limit: Limit = 50,
    offset: Offset = 0,
) -> Page[ExecucaoOut]:
    """Lançamentos visíveis ao perfil, do mais recente para o mais antigo."""
    stmt = (
        select(ExecucaoMeta)
        .join(
            PlanejamentoGeralObjetivo,
            PlanejamentoGeralObjetivo.id_planejamento_meta == ExecucaoMeta.pessoa_meta_id_pessoa_meta,
        )
        .join(PlanejamentoGeralObjetivo.planejamento)
        .options(selectinload(ExecucaoMeta.indicadores_execucao))
    )
    stmt = aplicar_visibilidade_planejamento(stmt, user)
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.scalars(
        stmt.order_by(ExecucaoMeta.meta_indicadorcol.desc()).offset(offset).limit(limit)
    ).all()
    return Page(items=[_para_saida(row) for row in rows], total=total, limit=limit, offset=offset)


@router.get("/{id_execucao}", response_model=ExecucaoOut, summary="Detalhar lançamento")
def detalhar(
    id_execucao: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> ExecucaoOut:
    """Um lançamento, se estiver no recorte do perfil."""
    row = _carregar(db, id_execucao)
    if not execucao_visivel(db, row, user):
        nao_encontrado("Lançamento não encontrado.")
    return _para_saida(row)


@router.post(
    "",
    response_model=ExecucaoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Lançar andamento e evidências",
)
def lancar(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*LANCAMENTO)),
    id_planejamento_meta: int = Form(...),
    id_meta: int = Form(...),
    percentual_de_andamento: Decimal = Form(...),
    indicadores_json: str = Form("[]"),
    comprovante: UploadFile | None = File(None),
    anexo: UploadFile | None = File(None),
) -> ExecucaoOut:
    """Uma única chamada atualiza o percentual e, se houver, anexa os arquivos.

    `indicadores_json` é uma lista opcional:
    `[{"id_indicador": 1, "percentual_de_andamento": 40}]`.
    """
    if percentual_de_andamento < 0 or percentual_de_andamento > Decimal("999.99"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "VALIDATION_ERROR", "message": "Percentual fora do intervalo permitido."},
        )
    try:
        indicadores = _indicadores_adapter.validate_python(json.loads(indicadores_json or "[]"))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "indicadores_json deve ser uma lista JSON válida.",
            },
        ) from exc

    if not pode_alterar_percentual(db, user):
        # Quem não é PROPLAN Instituição/Técnico não grava percentual.
        if percentual_de_andamento != 0 or any(
            (item.percentual_de_andamento or 0) != 0 for item in indicadores
        ):
            exigir_alterar_percentual(db, user)
        percentual_de_andamento = Decimal("0")
        indicadores = [
            IndicadorAndamentoIn(
                id_indicador=item.id_indicador,
                percentual_de_andamento=Decimal("0"),
            )
            for item in indicadores
        ]

    return lancar_andamento(
        db,
        user,
        id_planejamento_meta=id_planejamento_meta,
        id_meta=id_meta,
        percentual=percentual_de_andamento,
        indicadores=indicadores,
        comprovante=comprovante,
        anexo=anexo,
    )


@router.patch(
    "/{id_execucao}/percentual",
    response_model=ExecucaoOut,
    summary="Editar percentual do lançamento",
)
def editar_percentual(
    id_execucao: int,
    payload: ExecucaoPercentualUpdate,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*LANCAMENTO)),
) -> ExecucaoOut:
    """Administrador ou PROPLAN (Instituição/Técnico) altera só o percentual."""
    exigir_alterar_percentual(db, user)
    row = _carregar(db, id_execucao)
    if not execucao_visivel(db, row, user):
        nao_encontrado("Lançamento não encontrado.")
    return atualizar_percentual_execucao(
        db,
        user,
        row,
        percentual=payload.percentual_de_andamento,
    )


@router.patch(
    "/{id_execucao}",
    response_model=ExecucaoOut,
    summary="Editar lançamento completo (administrador)",
)
def editar_completo(
    id_execucao: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(PerfilLogin.ADMINISTRADOR)),
    id_planejamento_meta: int = Form(...),
    id_meta: int = Form(...),
    percentual_de_andamento: Decimal = Form(...),
    indicadores_json: str = Form("[]"),
    anexo: UploadFile | None = File(None),
) -> ExecucaoOut:
    """Administrador altera objetivo, meta, indicador, percentual e anexo."""
    if percentual_de_andamento < 0 or percentual_de_andamento > Decimal("999.99"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "VALIDATION_ERROR", "message": "Percentual fora do intervalo permitido."},
        )
    try:
        indicadores = _indicadores_adapter.validate_python(json.loads(indicadores_json or "[]"))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "indicadores_json deve ser uma lista JSON válida.",
            },
        ) from exc
    row = _carregar(db, id_execucao)
    return atualizar_execucao_completa(
        db,
        user,
        row,
        id_planejamento_meta=id_planejamento_meta,
        id_meta=id_meta,
        percentual=percentual_de_andamento,
        indicadores=indicadores,
        anexo=anexo,
    )


@router.delete(
    "/{id_execucao}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Excluir lançamento (administrador)",
)
def apagar(
    id_execucao: int,
    db: DbSession,
    _user: AuthenticatedUser = Depends(require_perfil(PerfilLogin.ADMINISTRADOR)),
) -> None:
    """Remove o lançamento e as evidências. Somente administrador."""
    row = _carregar(db, id_execucao)
    excluir_execucao(db, row)


@router.get(
    "/{id_execucao}/comprovante",
    summary="Baixar comprovante",
    response_class=FileResponse,
)
def baixar_comprovante(
    id_execucao: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> FileResponse:
    """Entrega o arquivo só para quem pode ver o lançamento."""
    return _baixar(db, user, id_execucao, "comprovante_path")


@router.get(
    "/{id_execucao}/anexo",
    summary="Baixar anexo",
    response_class=FileResponse,
)
def baixar_anexo(
    id_execucao: int,
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*TODOS)),
) -> FileResponse:
    """Entrega o anexo só para quem pode ver o lançamento."""
    return _baixar(db, user, id_execucao, "anexo_path")


def _baixar(db, user: AuthenticatedUser, id_execucao: int, campo: str) -> FileResponse:
    row = _carregar(db, id_execucao)
    if not execucao_visivel(db, row, user):
        nao_encontrado("Lançamento não encontrado.")
    relativo = getattr(row, campo)
    if not relativo:
        nao_encontrado("Este lançamento não tem esse arquivo.")
    caminho = caminho_seguro(relativo)
    return FileResponse(caminho, filename=caminho.name)
