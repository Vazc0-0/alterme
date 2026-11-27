"""Roteador: decide quais agentes devem tratar cada parte da mensagem."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from alterme.agentes.datas import DIAS_SEMANA
from alterme.llm import ModeloEstruturado

NomeAgente = Literal["agenda", "tarefas", "faculdade", "estudos", "abas", "conversa"]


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
- tarefas: coisas pontuais a fazer, com ou sem prazo (pagar conta, comprar algo, revisar um
  assunto uma vez), marcar algo como feito, ou perguntar o que está pendente.
- faculdade: GRADE de aulas fixas ("GA segunda 19h"), PROVAS, trabalhos e entregas de
  disciplinas com data, ou perguntar a grade/as próximas provas.
- estudos: METAS de estudo contínuas (certificações, cursos, portfólio, "X horas por semana"),
  "estudei 1h de AZ-900", planejar horários de estudo da semana, progresso dos estudos.
- abas: as abas que o Gabriel criou no app (listas e notas). Abas existentes: {abas}.
  Itens para uma dessas abas ("coloca leite na lista de compras", "anota que o Corinthians
  ganhou" com aba de futebol), marcar/tirar itens delas, ou pedir para CRIAR uma aba nova.
- conversa: cumprimentos, agradecimentos, perguntas gerais ou algo que nenhum outro trata.

Regras:
- Divida a mensagem por agente. Junte tudo de um mesmo agente em UMA parte.
- Cada `trecho` deve fazer sentido sozinho (repita datas se precisar).
- Se o pedido cita uma aba existente (ou pede uma aba nova) → abas, não tarefas.
- Prova, trabalho ou entrega de disciplina → faculdade (mesmo com horário).
- Reunião, consulta e compromissos com horário que não são da faculdade → agenda.
- Se houver parte "conversa", escreva a resposta em `resposta_conversa` (português, curta).
  Você é um assistente de organização; não invente fatos sobre a vida do Gabriel.
"""


async def rotear(
    modelo: ModeloEstruturado, texto: str, agora: datetime, abas: list[str] | None = None
) -> Roteamento:
    instrucoes = INSTRUCOES.format(
        agora=agora.strftime("%Y-%m-%d %H:%M"),
        dia_semana=DIAS_SEMANA[agora.weekday()],
        abas=", ".join(f"“{a}”" for a in abas) if abas else "nenhuma ainda",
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
