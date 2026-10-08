"""Cliente de teste e usuários falsos, sem abrir conexão com o MySQL."""

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.api.deps import AuthenticatedUser
from app.main import app
from app.models.enums import CategoriaPessoa, PerfilLogin
from app.models.pessoa import Pessoa, PessoaLogin


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """Sobe a API em memória e limpa overrides ao final de cada teste."""
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def usuario(perfil: PerfilLogin) -> AuthenticatedUser:
    """Monta um usuário autenticado só em memória, para testar o RBAC."""
    pessoa = Pessoa(
        id_pessoa=1,
        email="pessoa@pdi.local",
        senha_hash="hash",
        id_unidade=1,
        nome=f"Pessoa {perfil.name}",
        categoria=CategoriaPessoa.EXTERNO,
    )
    login = PessoaLogin(id_pessoa_login=1, pessoa_id=1, perfil=perfil)
    return AuthenticatedUser(pessoa=pessoa, login=login)
