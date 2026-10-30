"""Schemas Pydantic do fluxo de autenticação."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.enums import CategoriaPessoa, PerfilLogin

# Aceita e-mails institucionais e o domínio de laboratório `pdi.local`.
EmailCampo = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        min_length=5,
        max_length=120,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]


class LoginRequest(BaseModel):
    """Credenciais de acesso. A senha é validada contra `pessoa.senha_hash`."""

    email: EmailCampo
    password: str = Field(min_length=1, max_length=72)


class TokenResponse(BaseModel):
    """Resposta de login bem-sucedido."""

    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    perfil: PerfilLogin


class CurrentUserResponse(BaseModel):
    """Dados públicos do usuário autenticado (`GET /auth/me`)."""

    model_config = ConfigDict(from_attributes=True)

    id_pessoa: int
    email: EmailCampo
    nome: str | None = None
    id_unidade: int
    categoria: CategoriaPessoa
    perfil: PerfilLogin
    pode_alterar_percentual: bool = False
