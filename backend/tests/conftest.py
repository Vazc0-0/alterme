"""Peças falsas para testar o núcleo sem rede (sem Gemini e sem Google)."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from alterme.agentes.agenda import AgenteAgenda
from alterme.agentes.agenda.modelos import EventoExtraido, InterpretacaoAgenda
from alterme.ferramentas.calendario import ErroCalendario, EventoCriado, EventoExistente
from alterme.llm import ErroLLM
from alterme.nucleo.processador import Nucleo
from alterme.nucleo.propostas import RepositorioPropostas

FUSO = ZoneInfo("America/Sao_Paulo")
# Sexta-feira, 27/11/2026, 09:00
AGORA = datetime(2026, 11, 27, 9, 0, tzinfo=FUSO)


class ModeloFalso:
    """Devolve a interpretação configurada e guarda o que recebeu."""

    def __init__(self, resposta: InterpretacaoAgenda | Exception) -> None:
        self.resposta = resposta
        self.chamadas: list[dict] = []

    async def gerar(self, *, instrucoes, mensagem, esquema):
        self.chamadas.append({"instrucoes": instrucoes, "mensagem": mensagem})
        if isinstance(self.resposta, Exception):
            raise self.resposta
        return self.resposta


class CalendarioFalso:
    def __init__(self, existentes=None, falhar_em: str | None = None, falhar_listar=False):
        self.existentes = existentes or []
        self.criados = []
        self.falhar_em = falhar_em
        self.falhar_listar = falhar_listar

    async def listar_eventos(self, inicio, fim):
        if self.falhar_listar:
            raise ErroCalendario("sem acesso")
        return [e for e in self.existentes if e.inicio < fim and inicio < e.fim]

    async def criar_evento(self, evento):
        if evento.titulo == self.falhar_em:
            raise ErroCalendario("Google fora do ar")
        self.criados.append(evento)
        return EventoCriado(id=f"id{len(self.criados)}", titulo=evento.titulo)


def interpretacao(*eventos: EventoExtraido, mensagem="Beleza!", sobre_agenda=True):
    return InterpretacaoAgenda(sobre_agenda=sobre_agenda, eventos=list(eventos), mensagem=mensagem)


def evento(titulo="Reunião", inicio="2026-11-28T10:00", duracao=60) -> EventoExtraido:
    return EventoExtraido(titulo=titulo, inicio=inicio, duracao_minutos=duracao)


def existente(titulo, inicio, fim) -> EventoExistente:
    return EventoExistente(
        titulo=titulo,
        inicio=datetime.fromisoformat(inicio).replace(tzinfo=FUSO),
        fim=datetime.fromisoformat(fim).replace(tzinfo=FUSO),
    )


@pytest.fixture
def montar_nucleo():
    def _montar(resposta=None, calendario=None, com_agente=True):
        modelo = ModeloFalso(resposta if resposta is not None else ErroLLM("sem resposta"))
        calendario = calendario if calendario is not None else CalendarioFalso()
        nucleo = Nucleo(
            agente_agenda=AgenteAgenda(modelo) if com_agente else None,
            calendario=calendario,
            propostas=RepositorioPropostas(),
            fuso=FUSO,
            relogio=lambda: AGORA,
        )
        return nucleo, modelo, calendario

    return _montar
