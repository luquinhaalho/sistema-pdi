"""Hash de senha (bcrypt) e emissão/validação de JWT.

Autenticação usa apenas `pessoa.senha_hash`. A coluna `pessoa_login.senha`
(VARCHAR 45) não é consultada — não comporta hash seguro.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from jose import JWTError, jwt

from app.core.config import get_settings

# bcrypt limita a 72 bytes; o schema de login reforça esse teto.
_BCRYPT_MAX_BYTES = 72


def hash_password(plain_password: str) -> str:
    """Gera hash bcrypt compatível com `pessoa.senha_hash` (VARCHAR 200)."""
    password_bytes = plain_password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt(rounds=12))
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Compara senha em texto com o hash armazenado. Falha → False, sem exceção."""
    if not password_hash:
        return False
    try:
        password_bytes = plain_password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
        return bcrypt.checkpw(password_bytes, password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def password_stamp(senha_hash: str) -> str:
    """Trecho do hash da senha gravado no JWT. Trocar a senha invalida o token."""
    return hashlib.sha256(senha_hash.encode("utf-8")).hexdigest()[:16]


def create_access_token(
    *,
    subject: int,
    perfil: str,
    senha_hash: str,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Emite access token HS256 com `sub` = id_pessoa e `perfil` do RBAC."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.jwt_access_token_expire_minutes)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "perfil": perfil,
        "ph": password_stamp(senha_hash),
        "iat": int(now.timestamp()),
        "exp": expire,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Decodifica e valida assinatura/expiração. JWT inválido → JWTError."""
    settings = get_settings()
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )


class TokenDecodeError(Exception):
    """Token ausente, malformado, expirado ou com claims incompletos."""


def parse_token_subject_and_perfil(token: str) -> tuple[int, str, str]:
    """Extrai `(id_pessoa, perfil, carimbo_da_senha)` do JWT ou levanta `TokenDecodeError`."""
    try:
        payload = decode_access_token(token)
        sub = payload.get("sub")
        perfil = payload.get("perfil")
        stamp = payload.get("ph")
        if sub is None or perfil is None or not stamp:
            raise TokenDecodeError("claims incompletos")
        return int(sub), str(perfil), str(stamp)
    except (JWTError, ValueError, TypeError) as exc:
        raise TokenDecodeError(str(exc)) from exc
