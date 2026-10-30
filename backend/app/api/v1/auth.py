"""Rotas de autenticação: login e dados do usuário atual."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser, DbSession
from app.core.config import get_settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.pessoa import Pessoa
from app.schemas.auth import CurrentUserResponse, LoginRequest, TokenResponse
from app.schemas.usuario import MensagemOut, SenhaUpdate
from app.services.percentual_acesso import pode_alterar_percentual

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
        senha_hash=pessoa.senha_hash,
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
def me(current: CurrentUser, db: DbSession) -> CurrentUserResponse:
    """Retorna identidade e perfil do token Bearer atual."""
    return CurrentUserResponse(
        id_pessoa=current.pessoa.id_pessoa,
        email=current.pessoa.email,
        nome=current.pessoa.nome,
        id_unidade=current.pessoa.id_unidade,
        categoria=current.pessoa.categoria,
        perfil=current.perfil,
        pode_alterar_percentual=pode_alterar_percentual(db, current),
    )


@router.post(
    "/senha",
    response_model=MensagemOut,
    summary="Trocar a própria senha",
)
def trocar_senha(payload: SenhaUpdate, current: CurrentUser, db: DbSession) -> MensagemOut:
    """Confere a senha atual e grava um novo hash. O token antigo deixa de valer."""
    if payload.senha_nova == payload.senha_atual:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"code": "VALIDATION_ERROR", "message": "A senha nova deve ser diferente da atual."},
        )
    if not verify_password(payload.senha_atual, current.pessoa.senha_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "INVALID_CREDENTIALS", "message": "Senha atual inválida."},
            headers={"WWW-Authenticate": "Bearer"},
        )
    current.pessoa.senha_hash = hash_password(payload.senha_nova)
    db.add(current.pessoa)
    db.commit()
    return MensagemOut(message="Senha alterada. Entre novamente.")


@router.post(
    "/logout",
    response_model=MensagemOut,
    summary="Encerrar sessão",
)
def logout(_current: CurrentUser) -> MensagemOut:
    """O JWT não fica gravado no banco. O cliente deve apagar o token ao receber esta resposta.

    A troca de senha invalida tokens já emitidos. Este logout encerra o uso local da sessão.
    """
    return MensagemOut(message="Sessão encerrada. Descarte o token neste dispositivo.")
