"""Dependências FastAPI: sessão, usuário autenticado e RBAC por perfil."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.security import TokenDecodeError, parse_token_subject_and_perfil, password_stamp
from app.db.session import get_db
from app.models.enums import PerfilLogin
from app.models.pessoa import Pessoa, PessoaLogin

# Integra o cadeado "Authorize" no Swagger (/docs).
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    """Contexto de segurança anexado ao request após validar o JWT."""

    pessoa: Pessoa
    login: PessoaLogin

    @property
    def id_pessoa(self) -> int:
        return self.pessoa.id_pessoa

    @property
    def perfil(self) -> PerfilLogin:
        return self.login.perfil


def _unauthorized(message: str = "Não autenticado.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "UNAUTHORIZED", "message": message},
        headers={"WWW-Authenticate": "Bearer"},
    )


def _forbidden(message: str = "Acesso negado para este perfil.") -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"code": "FORBIDDEN", "message": message},
    )


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> AuthenticatedUser:
    """Exige Bearer JWT válido e vínculo em `pessoa_login`.

    O perfil efetivo é sempre relido do banco (não confia só no claim do token).
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Token ausente. Envie Authorization: Bearer <token>.")

    try:
        id_pessoa, _perfil_claim, stamp = parse_token_subject_and_perfil(credentials.credentials)
    except TokenDecodeError:
        raise _unauthorized("Token inválido ou expirado.") from None

    pessoa = db.scalar(
        select(Pessoa)
        .where(Pessoa.id_pessoa == id_pessoa)
        .options(selectinload(Pessoa.logins))
    )
    if pessoa is None or stamp != password_stamp(pessoa.senha_hash):
        raise _unauthorized("Token inválido ou expirado.")

    login = next(iter(pessoa.logins), None)
    if login is None:
        raise _forbidden("Usuário sem perfil de acesso configurado.")

    return AuthenticatedUser(pessoa=pessoa, login=login)


def require_perfil(*perfis_permitidos: PerfilLogin) -> Callable[..., AuthenticatedUser]:
    """Factory de dependência RBAC. Ex.: `Depends(require_perfil(PerfilLogin.ADMINISTRADOR))`."""

    permitted = set(perfis_permitidos)

    def _checker(
        current: Annotated[AuthenticatedUser, Depends(get_current_user)],
    ) -> AuthenticatedUser:
        if current.perfil not in permitted:
            raise _forbidden("Acesso negado para este perfil.")
        return current

    return _checker


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]
