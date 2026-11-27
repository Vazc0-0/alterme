"""Roteador: decide quais agentes devem tratar cada parte da mensagem."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from alterme.agentes.datas import DIAS_SEMANA
from alterme.llm import ModeloEstruturado

NomeAgente = Literal["agenda", "tarefas", "conversa"]


class Parte(BaseModel):
    agente: NomeAgente
    trecho: str = Field(description="O pedaço da mensagem que cabe a esse agente")


class Roteamento(BaseModel):
    partes: list[Parte] = Field(description="Uma entrada por agente envolvido")
    resposta_conversa: str = Field(
        default="",
        description="Se houver parte 'conversa', a resposta curta e simpática para ela",
    )


INSTRUCOES = """\
Você é o orquestrador do AlterMe, o assistente pessoal do Gabriel.
Agora é {agora} ({dia_semana}).

Agentes disponíveis:
- agenda: compromissos com HORÁRIO marcado (reuniões, aulas, consultas, eventos).
- tarefas: coisas a fazer, com ou sem prazo de DIA (entregar trabalho, estudar, pagar conta),
  marcar algo como feito, ou perguntar o que está pendente.
- conversa: cumprimentos, agradecimentos, perguntas gerais ou algo que nenhum outro trata.

Regras:
- Divida a mensagem por agente. Junte tudo de agenda em UMA parte e tudo de tarefas em UMA parte.
- Cada `trecho` deve fazer sentido sozinho (repita datas se precisar).
- Prova ou entrega com dia mas sem horário → tarefas. Com horário → agenda.
- Se houver parte "conversa", escreva a resposta em `resposta_conversa` (português, curta).
  Você é um assistente de organização; não invente fatos sobre a vida do Gabriel.
"""


async def rotear(modelo: ModeloEstruturado, texto: str, agora: datetime) -> Roteamento:
    instrucoes = INSTRUCOES.format(
        agora=agora.strftime("%Y-%m-%d %H:%M"), dia_semana=DIAS_SEMANA[agora.weekday()]
    )
    roteamento = await modelo.gerar(instrucoes=instrucoes, mensagem=texto, esquema=Roteamento)
    # Garante no máximo uma parte por agente, mantendo a ordem
    vistos: dict[str, Parte] = {}
    for parte in roteamento.partes:
        if parte.agente in vistos:
            vistos[parte.agente].trecho += " " + parte.trecho
        else:
            vistos[parte.agente] = parte.model_copy()
    roteamento.partes = list(vistos.values()) or [Parte(agente="conversa", trecho=texto)]
    return roteamento
