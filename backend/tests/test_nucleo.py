from datetime import UTC, datetime

from alterme.nucleo import MensagemEntrada, processar_mensagem
from alterme.nucleo.processador import BOAS_VINDAS


def _msg(texto: str) -> MensagemEntrada:
    return MensagemEntrada(
        canal="teste", usuario_id="1", texto=texto, recebida_em=datetime.now(UTC)
    )


async def test_saudacao_retorna_boas_vindas():
    resposta = await processar_mensagem(_msg("Oi"))
    assert resposta.texto == BOAS_VINDAS


async def test_ecoa_texto():
    resposta = await processar_mensagem(_msg("  reunião às 10h  "))
    assert resposta.texto == "Recebi: reunião às 10h"


async def test_texto_vazio():
    resposta = await processar_mensagem(_msg("   "))
    assert "Não entendi" in resposta.texto
