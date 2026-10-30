"""Consulta não cadastra usuário. Logout e troca de senha exigem token."""

from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.main import app
from app.models.enums import PerfilLogin
from tests.conftest import usuario


def test_consulta_nao_cadastra_usuario(client: TestClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: usuario(PerfilLogin.CONSULTA)
    resposta = client.post(
        "/api/v1/usuarios",
        json={
            "email": "novo@pdi.local",
            "senha": "Senha@123",
            "id_unidade": 1,
            "categoria": "Externo",
            "tipo": "Não Informada",
            "perfil": "Consulta",
        },
    )
    assert resposta.status_code == 403
    assert resposta.json()["error"]["code"] == "FORBIDDEN"


def test_logout_sem_token(client: TestClient) -> None:
    resposta = client.post("/api/v1/auth/logout")
    assert resposta.status_code == 401
    assert resposta.json()["error"]["code"] == "UNAUTHORIZED"


def test_troca_de_senha_sem_token(client: TestClient) -> None:
    resposta = client.post(
        "/api/v1/auth/senha",
        json={"senha_atual": "Admin@123", "senha_nova": "Outra@123"},
    )
    assert resposta.status_code == 401
    assert resposta.json()["error"]["code"] == "UNAUTHORIZED"
