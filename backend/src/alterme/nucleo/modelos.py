"""Contratos entre a API e o núcleo.

A API converte o que chega do app para `MensagemEntrada` e devolve `RespostaSaida`.
O núcleo não depende de HTTP nem do app: dá para testar e evoluir isolado.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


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


class RespostaSaida(BaseModel):
    texto: str
    proposta: Proposta | None = None
