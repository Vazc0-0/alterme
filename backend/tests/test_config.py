from alterme.config import Settings


def test_le_token_do_ambiente(monkeypatch):
    monkeypatch.setenv("API_TOKEN", "segredo")
    assert Settings(_env_file=None).api_token == "segredo"


def test_token_vazio_por_padrao(monkeypatch):
    monkeypatch.delenv("API_TOKEN", raising=False)
    assert Settings(_env_file=None).api_token == ""
