"""Peças falsas para testar o núcleo sem rede (sem Gemini e sem Google)."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from alterme.agentes.agenda.modelos import EventoExtraido, InterpretacaoAgenda
from alterme.agentes.estudos.modelos import InterpretacaoEstudos
from alterme.agentes.faculdade.modelos import InterpretacaoFaculdade
from alterme.agentes.tarefas.modelos import AcaoTarefa, InterpretacaoTarefas
from alterme.ferramentas.calendario import ErroCalendario, EventoCriado, EventoExistente
from alterme.memoria import (
    RepositorioEstudos,
    RepositorioFaculdade,
    RepositorioPropostas,
    RepositorioTarefas,
    criar_banco,
)
from alterme.nucleo.processador import Nucleo
from alterme.orquestrador.roteador import Parte, Roteamento

FUSO = ZoneInfo("America/Sao_Paulo")
# Sexta-feira, 27/11/2026, 09:00
AGORA = datetime(2026, 11, 27, 9, 0, tzinfo=FUSO)


class ModeloFalso:
    """Responde conforme o esquema pedido. Sem roteamento configurado, manda tudo para a agenda."""

    def __init__(self, respostas: dict) -> None:
        self.respostas = respostas
        self.chamadas: list[dict] = []

    async def gerar(self, *, instrucoes, mensagem, esquema):
        self.chamadas.append({"instrucoes": instrucoes, "mensagem": mensagem, "esquema": esquema})
        if esquema is Roteamento and Roteamento not in self.respostas:
            return Roteamento(partes=[Parte(agente="agenda", trecho=mensagem)])
        resposta = self.respostas[esquema]
        if isinstance(resposta, Exception):
            raise resposta
        return resposta

    def chamadas_de(self, esquema) -> list[dict]:
        return [c for c in self.chamadas if c["esquema"] is esquema]


class TranscritorFalso:
    def __init__(self, texto: str | Exception = "") -> None:
        self.texto = texto
        self.recebidos: list[tuple[int, str]] = []

    async def transcrever(self, *, audio: bytes, mime_type: str) -> str:
        self.recebidos.append((len(audio), mime_type))
        if isinstance(self.texto, Exception):
            raise self.texto
        return self.texto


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


def roteamento(*partes: tuple[str, str], conversa: str = "") -> Roteamento:
    return Roteamento(
        partes=[Parte(agente=a, trecho=t) for a, t in partes], resposta_conversa=conversa
    )


def tarefas_resp(*acoes: AcaoTarefa, mensagem="Anotado!") -> InterpretacaoTarefas:
    return InterpretacaoTarefas(acoes=list(acoes), mensagem=mensagem)


@pytest.fixture
def montar_nucleo():
    def _montar(
        resposta=None,
        calendario=None,
        com_agente=True,
        rota: Roteamento | None = None,
        tarefas: InterpretacaoTarefas | Exception | None = None,
        transcricao: str | Exception = "",
        faculdade=None,
        estudos=None,
    ):
        respostas: dict = {}
        if resposta is not None:
            respostas[InterpretacaoAgenda] = resposta
        if rota is not None:
            respostas[Roteamento] = rota
        if tarefas is not None:
            respostas[InterpretacaoTarefas] = tarefas
        if faculdade is not None:
            respostas[InterpretacaoFaculdade] = faculdade
        if estudos is not None:
            respostas[InterpretacaoEstudos] = estudos
        modelo = ModeloFalso(respostas)
        calendario = calendario if calendario is not None else CalendarioFalso()
        engine = criar_banco("sqlite://")
        repo_tarefas = RepositorioTarefas(engine)
        nucleo = Nucleo(
            modelo=modelo if com_agente else None,
            calendario=calendario,
            propostas=RepositorioPropostas(engine),
            tarefas=repo_tarefas,
            faculdade=RepositorioFaculdade(engine),
            estudos=RepositorioEstudos(engine),
            fuso=FUSO,
            relogio=lambda: AGORA,
            transcritor=TranscritorFalso(transcricao) if com_agente else None,
        )
        nucleo.repo_tarefas = repo_tarefas  # atalhos para os testes
        nucleo.repo_faculdade = nucleo._faculdade
        nucleo.repo_estudos = nucleo._estudos
        nucleo.transcritor_falso = nucleo._transcritor
        return nucleo, modelo, calendario

    return _montar
