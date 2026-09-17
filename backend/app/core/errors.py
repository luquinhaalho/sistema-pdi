"""Envelope de erro estável para o front, sem vazar stack ou SQL."""

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException


def _body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


async def validation_exception_handler(
    _request: Request, _exc: RequestValidationError
) -> JSONResponse:
    """Payload malformado (Pydantic). Detalhes de campo, sem internals."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=_body("VALIDATION_ERROR", "Dados inválidos. Verifique os campos enviados."),
    )


async def integrity_exception_handler(_request: Request, _exc: IntegrityError) -> JSONResponse:
    """Violação de UNIQUE/FK. Mensagem genérica de negócio."""
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content=_body("INTEGRITY_ERROR", "Não foi possível salvar: conflito ou vínculo inválido."),
    )


async def database_exception_handler(_request: Request, _exc: SQLAlchemyError) -> JSONResponse:
    """Falha de banco sem expor o dialeto ou a query."""
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content=_body("DATABASE_UNAVAILABLE", "Serviço temporariamente indisponível."),
    )


async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Última linha de defesa. Nunca inclui traceback na resposta.

    `HTTPException` segue o fluxo normal do FastAPI (401/403 das rotas).
    """
    if isinstance(exc, (HTTPException, StarletteHTTPException)):
        raise exc
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_body("INTERNAL_ERROR", "Erro interno. Tente novamente mais tarde."),
    )
