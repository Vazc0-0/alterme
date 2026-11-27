from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from alterme.api.dependencias import obter_nucleo
from alterme.api.main import app
from alterme.config import Settings, get_settings
from alterme.llm import ErroLLM
from tests.conftest import evento, interpretacao

TOKEN = "t"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


async def _audio(nucleo, mime="audio/mp4"):
    return await nucleo.processar_audio(
        audio=b"\x00" * 100, mime_type=mime, usuario_id="1", recebida_em=datetime.now(UTC)
    )


async def test_audio_vira_texto_e_segue_o_fluxo_normal(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo(interpretacao(evento()), transcricao="reunião amanhã às 10h")
    resposta = await _audio(nucleo)
    assert resposta.transcricao == "reunião amanhã às 10h"
    assert resposta.proposta is not None
    assert modelo.chamadas[0]["mensagem"] == "reunião amanhã às 10h"  # o roteador recebeu o texto


async def test_audio_sem_fala(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo(transcricao="")
    resposta = await _audio(nucleo)
    assert "Não ouvi nada" in resposta.texto
    assert modelo.chamadas == []


async def test_saudacao_por_audio(montar_nucleo):
    nucleo, _, _ = montar_nucleo(transcricao="Oi")
    resposta = await _audio(nucleo)
    assert resposta.transcricao == "Oi"
    assert "AlterMe" in resposta.texto


async def test_erro_na_transcricao(montar_nucleo):
    nucleo, _, _ = montar_nucleo(transcricao=ErroLLM("formato estranho"))
    assert "formato estranho" in (await _audio(nucleo)).texto


@pytest.fixture
def cliente(montar_nucleo):
    nucleo, _, _ = montar_nucleo(interpretacao(evento()), transcricao="reunião amanhã às 10h")
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, api_token=TOKEN)
    app.dependency_overrides[obter_nucleo] = lambda: nucleo
    with TestClient(app) as c:
        c.nucleo = nucleo
        yield c
    app.dependency_overrides.clear()


def _enviar(cliente, conteudo=b"abc", mime="audio/mp4", headers=AUTH):
    return cliente.post(
        "/v1/audio", files={"arquivo": ("voz.m4a", conteudo, mime)}, headers=headers
    )


def test_rota_audio(cliente):
    resposta = _enviar(cliente)
    assert resposta.status_code == 200
    assert resposta.json()["transcricao"] == "reunião amanhã às 10h"
    assert resposta.json()["proposta"] is not None


@pytest.mark.parametrize(
    ("enviado", "esperado"),
    [
        ("audio/webm;codecs=opus", "audio/webm"),
        ("video/webm", "audio/webm"),
        ("audio/x-m4a", "audio/mp4"),
        ("audio/mpeg", "audio/mpeg"),
    ],
)
def test_normaliza_tipo_do_audio(cliente, enviado, esperado):
    assert _enviar(cliente, mime=enviado).status_code == 200
    assert cliente.nucleo.transcritor_falso.recebidos[-1][1] == esperado


def test_recusa_o_que_nao_e_audio(cliente):
    assert _enviar(cliente, mime="image/png").status_code == 415


def test_recusa_audio_vazio_e_grande(cliente):
    assert _enviar(cliente, conteudo=b"").status_code == 400
    assert _enviar(cliente, conteudo=b"0" * (10 * 1024 * 1024 + 1)).status_code == 413


def test_audio_exige_token(cliente):
    assert _enviar(cliente, headers={}).status_code == 401
