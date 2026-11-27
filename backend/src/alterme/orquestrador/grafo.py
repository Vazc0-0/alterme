"""Orquestrador do AlterMe.

    rotear ──┬─► agenda ────┐
             ├─► tarefas ───┤
             ├─► faculdade ─┼─► juntar ─► resposta
             ├─► estudos ───┤
             ├─► abas ──────┤
             └─► conversa ──┘

O roteador divide a mensagem; cada parte vai em paralelo (asyncio.gather) para o
agente certo; `juntar` monta uma resposta única, na ordem da mensagem.

É o mesmo desenho de um grafo LangGraph com `Send` (fan-out), escrito em Python puro:
o LangGraph puxa uma DLL nativa (ormsgpack) que o Controle de Aplicativos do Windows
bloqueia. Ver ADR 0005. Os agentes são funções injetadas, então este módulo não sabe
nada de Gemini, Google ou banco.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime

from pydantic import BaseModel, Field

from alterme.llm import ModeloEstruturado
from alterme.nucleo.modelos import Proposta, RespostaSaida, TarefaAfetada
from alterme.observabilidade import metricas
from alterme.orquestrador.roteador import Parte, rotear

logger = logging.getLogger(__name__)


class ResultadoAgente(BaseModel):
    ordem: int
    agente: str
    texto: str = ""
    proposta: Proposta | None = None
    tarefas: list[TarefaAfetada] = Field(default_factory=list)
    abas: list[int] = Field(default_factory=list, description="Abas alteradas")


Executor = Callable[[str, datetime], Awaitable[ResultadoAgente]]


class Orquestrador:
    def __init__(
        self,
        *,
        modelo: ModeloEstruturado,
        nomes_abas: Callable[[], list[str]] | None = None,
        **executores: Executor,
    ) -> None:
        self._modelo = modelo
        self._nomes_abas = nomes_abas or list
        self._executores: dict[str, Executor] = executores

    async def ainvoke(self, estado: dict) -> dict:
        """Recebe {"texto", "agora"} e devolve {"resposta": RespostaSaida}."""
        texto: str = estado["texto"]
        agora: datetime = estado["agora"]

        with metricas.medir("agentes", "roteador"):
            roteamento = await rotear(self._modelo, texto, agora, self._nomes_abas())
        resultados = await asyncio.gather(
            *(
                self._executar(i, parte, agora, roteamento.resposta_conversa)
                for i, parte in enumerate(roteamento.partes)
            )
        )
        return {"resposta": self._juntar(list(resultados))}

    async def _executar(
        self, ordem: int, parte: Parte, agora: datetime, resposta_conversa: str
    ) -> ResultadoAgente:
        if parte.agente == "conversa":
            texto = resposta_conversa or "Tô aqui! Me fala o que precisa organizar."
            return ResultadoAgente(ordem=ordem, agente="conversa", texto=texto)
        executor = self._executores.get(parte.agente)
        if executor is None:
            return ResultadoAgente(
                ordem=ordem, agente=parte.agente, texto="Ainda não sei cuidar disso."
            )
        try:
            with metricas.medir("agentes", parte.agente):
                resultado = await executor(parte.trecho, agora)
        except Exception:  # noqa: BLE001 - um agente com problema não derruba os outros
            logger.exception("Agente %s falhou", parte.agente)
            resultado = ResultadoAgente(
                ordem=ordem, agente=parte.agente, texto=f"({parte.agente}) Algo deu errado aqui."
            )
        return resultado.model_copy(update={"ordem": ordem})

    @staticmethod
    def _juntar(resultados: list[ResultadoAgente]) -> RespostaSaida:
        resultados = sorted(resultados, key=lambda r: r.ordem)
        textos = [r.texto for r in resultados if r.texto]
        propostas = [r.proposta for r in resultados if r.proposta]
        afetadas = [t for r in resultados for t in r.tarefas]
        abas = sorted({a for r in resultados for a in r.abas})
        return RespostaSaida(
            abas_alteradas=abas,
            texto="\n\n".join(textos) or "Feito.",
            proposta=propostas[0] if propostas else None,
            propostas=propostas,
            tarefas=afetadas,
        )


def montar_grafo(
    *,
    modelo: ModeloEstruturado,
    nomes_abas: Callable[[], list[str]] | None = None,
    **executores: Executor,
) -> Orquestrador:
    return Orquestrador(modelo=modelo, nomes_abas=nomes_abas, **executores)
