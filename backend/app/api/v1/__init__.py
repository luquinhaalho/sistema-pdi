"""API versionada. Cada domínio tem o próprio APIRouter."""

from fastapi import APIRouter

from app.api.v1 import (
    auth,
    dashboard,
    execucoes,
    feedbacks,
    importacao,
    indicadores,
    metas,
    notificacoes,
    objetivos,
    pdis,
    planejamentos,
    unidades,
    usuarios,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(usuarios.router)
api_router.include_router(unidades.router)
api_router.include_router(pdis.router)
api_router.include_router(objetivos.router)
api_router.include_router(metas.router)
api_router.include_router(indicadores.router)
api_router.include_router(planejamentos.router)
api_router.include_router(execucoes.router)
api_router.include_router(notificacoes.router)
api_router.include_router(dashboard.router)
api_router.include_router(importacao.router)
api_router.include_router(feedbacks.router)
