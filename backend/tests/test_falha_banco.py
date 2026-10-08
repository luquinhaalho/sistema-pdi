"""Falha de banco vira 503, sem SQL nem stack na resposta."""

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.api.deps import get_current_user, get_db
from app.main import app
from app.models.enums import PerfilLogin
from tests.conftest import usuario


class _SessaoIndisponivel:
    """Imita a sessão só o bastante para a rota disparar o erro de banco."""

    def scalar(self, *_args, **_kwargs):
        raise OperationalError("SELECT 1", {}, Exception("banco indisponivel"))

    def scalars(self, *_args, **_kwargs):
        raise OperationalError("SELECT 1", {}, Exception("banco indisponivel"))

    def close(self) -> None:
        return None


def _sessao_indisponivel():
    yield _SessaoIndisponivel()


def test_login_com_banco_indisponivel(client: TestClient) -> None:
    app.dependency_overrides[get_db] = _sessao_indisponivel
    resposta = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@pdi.local", "password": "Admin@123"},
    )
    assert resposta.status_code == 503
    corpo = resposta.json()
    assert corpo["error"]["code"] == "DATABASE_UNAVAILABLE"
    assert "banco indisponivel" not in resposta.text
    assert "OperationalError" not in resposta.text


def test_listagem_com_banco_indisponivel(client: TestClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: usuario(PerfilLogin.ADMINISTRADOR)
    app.dependency_overrides[get_db] = _sessao_indisponivel
    resposta = client.get("/api/v1/objetivos")
    assert resposta.status_code == 503
    assert resposta.json()["error"]["code"] == "DATABASE_UNAVAILABLE"
    assert "SELECT" not in resposta.text
