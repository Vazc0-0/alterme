"""Contratos entre a API e o núcleo.

A API converte o que chega do app para `MensagemEntrada` e devolve `RespostaSaida`.
O núcleo não depende de HTTP nem do app: dá para testar e evoluir isolado.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

Categoria = Literal["diaria", "faculdade", "estudo", "trabalho", "pessoal"]
Prioridade = Literal["baixa", "media", "alta"]


class MensagemEntrada(BaseModel):
    canal: str = Field(description="Origem da mensagem, ex.: 'app'")
    usuario_id: str
    texto: str
    recebida_em: datetime


class EventoProposto(BaseModel):
    titulo: str
    inicio: datetime
    fim: datetime
    lembrete_minutos: int = 30
    local: str | None = None
    avisos: list[str] = Field(
        default_factory=list, description="Alertas que não impedem a aprovação"
    )


class Proposta(BaseModel):
    id: str
    tipo: Literal["criar_eventos"] = "criar_eventos"
    eventos: list[EventoProposto]
    status: Literal["pendente", "aprovada", "recusada"] = "pendente"


class Tarefa(BaseModel):
    id: int
    titulo: str
    categoria: str
    prazo: date | None = None
    prioridade: str = "media"
    status: Literal["pendente", "concluida"] = "pendente"


class TarefaAfetada(BaseModel):
    acao: Literal["criada", "concluida"]
    tarefa: Tarefa


class RespostaSaida(BaseModel):
    texto: str
    proposta: Proposta | None = None
    tarefas: list[TarefaAfetada] = Field(default_factory=list)
    transcricao: str | None = Field(
        default=None, description="Quando a mensagem veio por áudio: o que foi entendido"
    )


class EventoDoDia(BaseModel):
    titulo: str
    inicio: datetime
    fim: datetime


class Hoje(BaseModel):
    data: date
    eventos: list[EventoDoDia]
    tarefas: list[Tarefa]
    aviso: str | None = None
