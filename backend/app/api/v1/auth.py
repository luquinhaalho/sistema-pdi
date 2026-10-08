"""Rotas de autenticação: login e dados do usuário atual."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.security import create_access_token, verify_password
from app.models.pessoa import Pessoa
from app.schemas.auth import CurrentUserResponse, LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["autenticação"])

_LOGIN_FAIL_MSG = "E-mail ou senha inválidos."


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Autenticar e obter JWT",
    responses={
        401: {"description": "Credenciais inválidas"},
        403: {"description": "Usuário sem perfil em pessoa_login"},
    },
)
def login(payload: LoginRequest, db: DbSession) -> TokenResponse:
    """Valida `pessoa.email` + `pessoa.senha_hash` e exige linha em `pessoa_login`.

    Mensagem de falha de credencial é única (não revela se o e-mail existe).
    `pessoa_login.senha` não é usada.
    """
    settings = get_settings()
    email = payload.email.lower().strip()

    pessoa = db.scalar(
        select(Pessoa)
        .where(Pessoa.email == email)
        .options(selectinload(Pessoa.logins))
    )

    # Sempre avalia a senha (ou um dummy) para reduzir timing óbvio de enumeração.
    password_hash = pessoa.senha_hash if pessoa is not None else None
    password_ok = verify_password(payload.password, password_hash or "")

    if pessoa is None or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": _LOGIN_FAIL_MSG},
            headers={"WWW-Authenticate": "Bearer"},
        )

    login_row = next(iter(pessoa.logins), None)
    if login_row is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "NO_PROFILE",
                "message": "Usuário sem perfil de acesso configurado.",
            },
        )

    token = create_access_token(
        subject=pessoa.id_pessoa,
        perfil=login_row.perfil.value,
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.jwt_access_token_expire_minutes,
        perfil=login_row.perfil,
    )


@router.get(
    "/me",
    response_model=CurrentUserResponse,
    summary="Usuário autenticado",
)
def me(current: CurrentUser) -> CurrentUserResponse:
    """Retorna identidade e perfil do token Bearer atual."""
    return CurrentUserResponse(
        id_pessoa=current.pessoa.id_pessoa,
        email=current.pessoa.email,
        nome=current.pessoa.nome,
        id_unidade=current.pessoa.id_unidade,
        perfil=current.perfil,
    )
