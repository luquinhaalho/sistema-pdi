"""Envelope de erro estável para o front, sem vazar stack ou SQL."""

from fastapi import HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException


def _body(code: str, message: str) -> dict:
    return {"error": {"code": code, "message": message}}


def _from_http_detail(detail: object, fallback_code: str) -> dict:
    """Normaliza `HTTPException.detail` (str ou dict) para o envelope padrão."""
    if isinstance(detail, dict):
        code = str(detail.get("code") or fallback_code)
        message = str(detail.get("message") or detail.get("detail") or "Erro na requisição.")
        return _body(code, message)
    return _body(fallback_code, str(detail) if detail else "Erro na requisição.")


async def http_exception_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """401/403/404 etc. no mesmo formato `{error: {code, message}}`."""
    fallback = {
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
    }.get(exc.status_code, "HTTP_ERROR")
    headers = getattr(exc, "headers", None)
    return JSONResponse(
        status_code=exc.status_code,
        content=_from_http_detail(exc.detail, fallback),
        headers=headers,
    )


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
    """Última linha de defesa. Nunca inclui traceback na resposta."""
    if isinstance(exc, (HTTPException, StarletteHTTPException)):
        raise exc
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=_body("INTERNAL_ERROR", "Erro interno. Tente novamente mais tarde."),
    )
