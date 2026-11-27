"""Monta o núcleo com as peças REAIS (sem chamar rede), para pegar erro de ligação."""

from alterme.api.dependencias import obter_nucleo
from alterme.config import get_settings
from alterme.nucleo.processador import Nucleo


def _montar(monkeypatch, chave: str) -> Nucleo:
    monkeypatch.setenv("GEMINI_API_KEY", chave)
    monkeypatch.setenv("DATABASE_URL", "sqlite://")
    get_settings.cache_clear()
    obter_nucleo.cache_clear()
    try:
        return obter_nucleo()
    finally:
        get_settings.cache_clear()
        obter_nucleo.cache_clear()


def test_monta_nucleo_real_com_chave(monkeypatch):
    nucleo = _montar(monkeypatch, "chave-falsa")
    assert isinstance(nucleo, Nucleo)
    assert nucleo._grafo is not None
    assert nucleo._transcritor is not None
    assert nucleo._calendario is not None


def test_monta_nucleo_real_sem_chave(monkeypatch):
    nucleo = _montar(monkeypatch, "")
    assert nucleo._grafo is None
    assert nucleo._transcritor is None
