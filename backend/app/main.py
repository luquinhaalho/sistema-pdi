"""Ponto de entrada FastAPI. Swagger em /docs; rotas de negócio virão em api/v1."""

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.api.v1 import api_router
from app.core.config import get_settings
from app.core.errors import (
    database_exception_handler,
    http_exception_handler,
    integrity_exception_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app import models as _models  # noqa: F401  — registra mapeamentos SQLAlchemy
from starlette.exceptions import HTTPException as StarletteHTTPException

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description=(
        "API REST do monitoramento do PDI. Autenticação JWT com senha em "
        "`pessoa.senha_hash` e RBAC via `pessoa_login.perfil`. "
        "No Swagger, use Authorize com o Bearer token do `/api/v1/auth/login`."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# Em desenvolvimento o Vite pode trocar de porta (5173, 5174…); o regex cobre isso.
_cors_kw: dict = {
    "allow_origins": settings.cors_origin_list,
    "allow_credentials": True,
    "allow_methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    "allow_headers": ["Authorization", "Content-Type"],
}
if settings.app_env == "development":
    _cors_kw["allow_origin_regex"] = r"http://(localhost|127\.0\.0\.1)(:\d+)?"

app.add_middleware(CORSMiddleware, **_cors_kw)

app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(IntegrityError, integrity_exception_handler)
app.add_exception_handler(SQLAlchemyError, database_exception_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["sistema"], summary="Checagem simples de disponibilidade")
def health() -> dict[str, str]:
    """Usado por monitoramento e pelo front para saber se a API está no ar."""
    return {"status": "ok"}
