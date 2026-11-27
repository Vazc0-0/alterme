import json
import logging

import pytest

from alterme.observabilidade import FormatoJSON, Metricas, metricas
from tests.conftest import roteamento


def test_metricas_agrega_e_mede_erros():
    m = Metricas()
    m.registrar("llm", "modelo-a", 100)
    m.registrar("llm", "modelo-a", 300, erro=True)
    with pytest.raises(ValueError), m.medir("agentes", "agenda"):
        raise ValueError
    painel = m.painel()
    assert painel["llm"]["modelo-a"] == {"total": 2, "erros": 1, "ms_medio": 200.0, "ms_max": 300.0}
    assert painel["agentes"]["agenda"]["erros"] == 1


def test_log_em_json():
    registro = logging.LogRecord(
        "alterme.http", logging.INFO, __file__, 1, "GET /x → 200", None, None
    )
    registro.request_id, registro.status = "abc", 200
    dados = json.loads(FormatoJSON().format(registro))
    assert dados["mensagem"] == "GET /x → 200"
    assert dados["request_id"] == "abc"


async def test_orquestrador_registra_tempo_dos_agentes(montar_nucleo):
    from datetime import UTC, datetime

    from alterme.nucleo import MensagemEntrada

    metricas.reiniciar()
    nucleo, _, _ = montar_nucleo(rota=roteamento(("conversa", "oi"), conversa="Oi!"))
    await nucleo.processar(
        MensagemEntrada(canal="t", usuario_id="1", texto="e aí", recebida_em=datetime.now(UTC))
    )
    assert metricas.painel()["agentes"]["roteador"]["total"] == 1
