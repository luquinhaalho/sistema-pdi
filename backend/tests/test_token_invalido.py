"""Token ausente, inválido ou expirado deve responder 401, sem vazar detalhe interno."""

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from jose import jwt

from app.core.config import get_settings


def _token(secret: str | None = None, *, expirado: bool = False) -> str:
    settings = get_settings()
    expira = datetime.now(timezone.utc) + timedelta(minutes=-5 if expirado else 5)
    payload = {"sub": "1", "perfil": "Administrador", "exp": expira}
    return jwt.encode(payload, secret or settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def test_token_ausente(client: TestClient) -> None:
    resposta = client.get("/api/v1/auth/me")
    assert resposta.status_code == 401
    corpo = resposta.json()
    assert corpo["error"]["code"] == "UNAUTHORIZED"
    assert "traceback" not in resposta.text.lower()


def test_token_malformado(client: TestClient) -> None:
    resposta = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer nao-e-um-jwt"})
    assert resposta.status_code == 401
    assert resposta.json()["error"]["code"] == "UNAUTHORIZED"


def test_token_assinatura_invalida(client: TestClient) -> None:
    token = _token(secret="segredo-diferente-do-configurado")
    resposta = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resposta.status_code == 401
    assert resposta.json()["error"]["code"] == "UNAUTHORIZED"


def test_token_expirado(client: TestClient) -> None:
    resposta = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {_token(expirado=True)}"},
    )
    assert resposta.status_code == 401
    assert resposta.json()["error"]["code"] == "UNAUTHORIZED"
