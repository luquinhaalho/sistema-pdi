"""Importação da planilha antiga de monitoramento para o schema atual.

O script ETL (`scripts_etl`) continua para uma etapa posterior.
Esta rota é o método operacional de carga, usado por Administrador
e Gestor Estratégico.
"""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.api.deps import AuthenticatedUser, DbSession, require_perfil
from app.core.config import get_settings
from app.core.rbac import IMPORTACAO
from app.schemas.importacao import ImportacaoPlanilhaOut
from app.services.planilha import importar_planilha

router = APIRouter(prefix="/importacao", tags=["importação"])


@router.post(
    "/planilha",
    response_model=ImportacaoPlanilhaOut,
    status_code=status.HTTP_201_CREATED,
    summary="Importar planilha antiga de monitoramento",
)
def importar(
    db: DbSession,
    user: AuthenticatedUser = Depends(require_perfil(*IMPORTACAO)),
    arquivo: UploadFile = File(...),
    aplicar_planejamento: bool = Form(False),
    prazo_final: int | None = Form(None),
) -> ImportacaoPlanilhaOut:
    """Lê o CSV de monitoramento da UFJ e grava ou atualiza o banco.

    Objetivos, metas, indicadores, percentual, consecução e índices trimestrais
    entram nessa chamada. Importar de novo o mesmo arquivo atualiza o andamento,
    sem duplicar as metas. Responsáveis que ainda não existem são criados como
    unidade, sem login.
    """
    settings = get_settings()
    conteudo = arquivo.file.read(settings.max_upload_bytes + 1)
    if len(conteudo) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={"code": "FILE_TOO_LARGE", "message": "Arquivo maior que o limite permitido."},
        )
    nome = (arquivo.filename or "").lower()
    if not nome.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "INVALID_FILE", "message": "Envie um arquivo .csv."},
        )
    return importar_planilha(
        db,
        user,
        conteudo,
        aplicar_planejamento=aplicar_planejamento,
        prazo_final=prazo_final,
    )
