"""Peças do deploy: Postgres e token do Google por variável de ambiente."""

import base64
import json
from datetime import UTC, datetime, timedelta

import pytest

from alterme.ferramentas.calendario import ErroCalendario, carregar_credenciais, ler_token_json
from alterme.memoria.banco import normalizar_url

TOKEN = {
    "token": "ya29.falso",
    "refresh_token": "1//falso",
    "client_id": "123.apps.googleusercontent.com",
    "client_secret": "segredo",
    "token_uri": "https://oauth2.googleapis.com/token",
    "scopes": ["https://www.googleapis.com/auth/calendar.events"],
    "expiry": (datetime.now(UTC) + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
}


def test_normaliza_url_da_neon():
    neon = "postgresql://u:s@ep-x.sa-east-1.aws.neon.tech/neondb?sslmode=require"
    assert normalizar_url(neon).startswith("postgresql+psycopg://u:s@ep-x")
    assert normalizar_url("postgres://a@b/c") == "postgresql+psycopg://a@b/c"
    assert normalizar_url("sqlite:///x.db") == "sqlite:///x.db"


def test_token_puro_ou_base64():
    puro = json.dumps(TOKEN)
    em_base64 = base64.b64encode(puro.encode()).decode()
    assert ler_token_json(puro) == ler_token_json(em_base64) == TOKEN


def test_credenciais_pela_variavel(tmp_path):
    credenciais = carregar_credenciais(tmp_path / "nao-existe.json", json.dumps(TOKEN))
    assert credenciais.valid
    assert credenciais.refresh_token == "1//falso"


def test_sem_arquivo_e_sem_variavel(tmp_path):
    with pytest.raises(ErroCalendario, match="não autorizado"):
        carregar_credenciais(tmp_path / "nao-existe.json", "")


def test_variavel_invalida(tmp_path):
    with pytest.raises(ErroCalendario, match="inválido"):
        carregar_credenciais(tmp_path / "x.json", "isso não é json nem base64")


def test_producao_desliga_docs(monkeypatch):
    import importlib

    import alterme.api.main as modulo
    from alterme.config import get_settings

    monkeypatch.setenv("AMBIENTE", "prod")
    get_settings.cache_clear()
    try:
        prod = importlib.reload(modulo)
        rotas = {getattr(r, "path", None) for r in prod.app.routes}
        assert "/docs" not in rotas and "/openapi.json" not in rotas
        assert "/v1/mensagens" in rotas
    finally:
        monkeypatch.setenv("AMBIENTE", "dev")
        get_settings.cache_clear()
        importlib.reload(modulo)
