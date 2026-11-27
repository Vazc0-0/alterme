import pytest
from fastapi.testclient import TestClient

from alterme import __version__
from alterme.api.main import app
from alterme.config import Settings, get_settings

TOKEN = "token-de-teste"


@pytest.fixture
def cliente():
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, api_token=TOKEN)
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _auth(token: str = TOKEN) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_e_publico(cliente):
    resposta = cliente.get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok", "versao": __version__}


def test_mensagem_com_token(cliente):
    resposta = cliente.post("/v1/mensagens", json={"texto": "reunião às 10h"}, headers=_auth())
    assert resposta.status_code == 200
    assert resposta.json() == {"texto": "Recebi: reunião às 10h"}


def test_mensagem_sem_token(cliente):
    resposta = cliente.post("/v1/mensagens", json={"texto": "oi"})
    assert resposta.status_code == 401


def test_mensagem_com_token_errado(cliente):
    resposta = cliente.post("/v1/mensagens", json={"texto": "oi"}, headers=_auth("errado"))
    assert resposta.status_code == 401


def test_mensagem_vazia_e_rejeitada(cliente):
    resposta = cliente.post("/v1/mensagens", json={"texto": ""}, headers=_auth())
    assert resposta.status_code == 422


def test_falha_fechada_sem_token_configurado():
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, api_token="")
    try:
        with TestClient(app) as c:
            resposta = c.post("/v1/mensagens", json={"texto": "oi"}, headers=_auth())
        assert resposta.status_code == 503
    finally:
        app.dependency_overrides.clear()


def test_cors_permite_expo_web(cliente):
    resposta = cliente.options(
        "/v1/mensagens",
        headers={
            "Origin": "http://localhost:8081",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert resposta.status_code == 200
    assert resposta.headers["access-control-allow-origin"] == "http://localhost:8081"
