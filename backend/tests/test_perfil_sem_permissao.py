"""Perfil Consulta não grava catálogo, mesmo com usuário autenticado."""

from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.main import app
from app.models.enums import PerfilLogin
from tests.conftest import usuario


def test_consulta_nao_cria_objetivo(client: TestClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: usuario(PerfilLogin.CONSULTA)
    resposta = client.post(
        "/api/v1/objetivos",
        json={
            "codigo": "G-1",
            "descricao": "Governança",
            "macroprocesso": "Gerencial",
        },
    )
    assert resposta.status_code == 403
    assert resposta.json()["error"]["code"] == "FORBIDDEN"


def test_consulta_nao_importa_planilha(client: TestClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: usuario(PerfilLogin.CONSULTA)
    resposta = client.post(
        "/api/v1/importacao/planilha",
        files={"arquivo": ("monitoramento.csv", b"a,b\n1,2\n", "text/csv")},
        data={"aplicar_planejamento": "false"},
    )
    assert resposta.status_code == 403
    assert resposta.json()["error"]["code"] == "FORBIDDEN"


def test_consulta_nao_lista_feedbacks(client: TestClient) -> None:
    app.dependency_overrides[get_current_user] = lambda: usuario(PerfilLogin.CONSULTA)
    resposta = client.get("/api/v1/feedbacks")
    assert resposta.status_code == 403
    assert resposta.json()["error"]["code"] == "FORBIDDEN"
