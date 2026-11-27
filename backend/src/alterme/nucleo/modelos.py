"""Contratos entre a API e o núcleo.

A API converte o que chega do app para `MensagemEntrada` e devolve `RespostaSaida`.
O núcleo não depende de HTTP nem do app: dá para testar e evoluir isolado.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class MensagemEntrada(BaseModel):
    canal: str = Field(description="Origem da mensagem, ex.: 'app'")
    usuario_id: str
    texto: str
    recebida_em: datetime


class RespostaSaida(BaseModel):
    texto: str
