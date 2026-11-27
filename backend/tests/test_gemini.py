"""Testa a troca automática de modelo sem chamar a API de verdade."""

import pytest
from google.genai import errors

from alterme.agentes.agenda.modelos import InterpretacaoAgenda
from alterme.llm import ErroLLM
from alterme.llm.gemini import ModeloGemini

OK = InterpretacaoAgenda(sobre_agenda=False, eventos=[], mensagem="oi")


class Resposta:
    parsed = OK
    text = OK.model_dump_json()


def _erro(codigo: int) -> errors.APIError:
    return errors.APIError(codigo, {"error": {"code": codigo, "message": "x", "status": "X"}})


class ClienteFalso:
    def __init__(self, comportamento: dict):
        self.comportamento = comportamento
        self.tentados: list[str] = []
        self.aio = self
        self.models = self

    async def generate_content(self, *, model, contents, config):
        self.tentados.append(model)
        resultado = self.comportamento.get(model, Resposta())
        if isinstance(resultado, Exception):
            raise resultado
        return resultado


async def _gerar(cliente):
    modelo = ModeloGemini(
        api_key="", modelos=["principal", "reserva1", "reserva2"], cliente=cliente
    )
    return await modelo.gerar(instrucoes="i", mensagem="m", esquema=InterpretacaoAgenda)


async def test_usa_o_principal_quando_funciona():
    cliente = ClienteFalso({})
    assert await _gerar(cliente) == OK
    assert cliente.tentados == ["principal"]


async def test_troca_quando_sobrecarregado():
    cliente = ClienteFalso({"principal": _erro(503), "reserva1": _erro(404)})
    assert await _gerar(cliente) == OK
    assert cliente.tentados == ["principal", "reserva1", "reserva2"]


async def test_todos_sem_cota():
    cliente = ClienteFalso({m: _erro(429) for m in ["principal", "reserva1", "reserva2"]})
    with pytest.raises(ErroLLM, match="Limite gratuito"):
        await _gerar(cliente)


async def test_chave_invalida_nao_tenta_outros():
    cliente = ClienteFalso({"principal": _erro(400)})
    with pytest.raises(ErroLLM, match="GEMINI_API_KEY"):
        await _gerar(cliente)
    assert cliente.tentados == ["principal"]


class RespostaTexto:
    def __init__(self, texto):
        self.text = texto
        self.parsed = None


async def test_transcrever_usa_reserva_e_limpa_sem_fala():
    cliente = ClienteFalso(
        {"principal": _erro(503), "reserva1": RespostaTexto("  reunião às 10h \n")}
    )
    modelo = ModeloGemini(api_key="", modelos=["principal", "reserva1"], cliente=cliente)
    assert await modelo.transcrever(audio=b"x", mime_type="audio/mp4") == "reunião às 10h"

    cliente2 = ClienteFalso({"principal": RespostaTexto("SEM_FALA")})
    modelo2 = ModeloGemini(api_key="", modelos=["principal"], cliente=cliente2)
    assert await modelo2.transcrever(audio=b"x", mime_type="audio/mp4") == ""
