"""Contrato da camada de LLM.

Os agentes só conhecem `ModeloEstruturado`. Trocar de provedor (Gemini, Groq, Claude…)
é criar outra implementação deste protocolo, sem mexer nos agentes.
"""

from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ErroLLM(Exception):
    """Falha ao consultar o modelo (rede, limite de uso, resposta inválida)."""


class ModeloEstruturado(Protocol):
    async def gerar(self, *, instrucoes: str, mensagem: str, esquema: type[T]) -> T:
        """Gera uma resposta já validada no formato `esquema`."""
        ...


class Transcritor(Protocol):
    async def transcrever(self, *, audio: bytes, mime_type: str) -> str:
        """Devolve o texto falado no áudio ('' se não houver fala)."""
        ...
