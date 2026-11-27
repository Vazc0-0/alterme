"""Núcleo do AlterMe: recebe mensagens, aciona agentes e cuida das aprovações.

Na v0.2 só existe o agente de Agenda. Na v0.3 o orquestrador entra aqui e passa a
escolher entre vários agentes, sem que a API ou o app precisem mudar.
"""

import logging
from datetime import datetime, timedelta

from alterme.agentes.agenda import AgenteAgenda
from alterme.ferramentas.calendario import Calendario, ErroCalendario, EventoExistente
from alterme.llm import ErroLLM
from alterme.nucleo.modelos import MensagemEntrada, RespostaSaida
from alterme.nucleo.propostas import RepositorioPropostas
from alterme.validacao import validar_eventos

logger = logging.getLogger(__name__)

BOAS_VINDAS = (
    "Oi! Eu sou o AlterMe, sua versão organizada. 🗓️\n"
    "Me fala seus compromissos, tipo “reunião amanhã às 10h”, que eu preparo "
    "tudo pra você aprovar antes de ir pra agenda."
)
SAUDACOES = {"oi", "olá", "ola", "ajuda", "bom dia", "boa tarde", "boa noite"}


class ErroProposta(Exception):
    def __init__(self, mensagem: str, status: int) -> None:
        super().__init__(mensagem)
        self.status = status


class Nucleo:
    def __init__(
        self,
        *,
        agente_agenda: AgenteAgenda | None,
        calendario: Calendario | None,
        propostas: RepositorioPropostas,
        fuso,
        relogio=None,
    ) -> None:
        self._agente = agente_agenda
        self._calendario = calendario
        self._propostas = propostas
        self._fuso = fuso
        self._relogio = relogio or (lambda: datetime.now(fuso))

    async def processar(self, mensagem: MensagemEntrada) -> RespostaSaida:
        texto = mensagem.texto.strip()
        if not texto:
            return RespostaSaida(texto="Não entendi. Pode mandar de novo?")
        if texto.lower().strip("!?.") in SAUDACOES:
            return RespostaSaida(texto=BOAS_VINDAS)
        if self._agente is None:
            return RespostaSaida(
                texto="Ainda não tenho um modelo de IA configurado (falta a GEMINI_API_KEY)."
            )

        agora = self._relogio()
        try:
            interpretacao = await self._agente.interpretar(texto, agora)
        except ErroLLM as erro:
            return RespostaSaida(texto=f"Tive um problema pra pensar agora: {erro}")

        if not interpretacao.sobre_agenda or not interpretacao.eventos:
            return RespostaSaida(texto=interpretacao.mensagem)

        existentes, aviso_conflitos = await self._eventos_existentes(interpretacao.eventos, agora)
        resultado = validar_eventos(
            interpretacao.eventos, agora=agora, existentes=existentes, fuso=self._fuso
        )

        partes = [interpretacao.mensagem] if interpretacao.mensagem else []
        partes += resultado.erros
        if not resultado.eventos:
            return RespostaSaida(texto="\n".join(partes) or "Não consegui montar esse evento.")

        if aviso_conflitos:
            for evento in resultado.eventos:
                evento.avisos.append(aviso_conflitos)
        proposta = self._propostas.criar(resultado.eventos)
        partes.append("Confere e aprova pra eu colocar na sua agenda:")
        return RespostaSaida(texto="\n".join(partes), proposta=proposta)

    async def aprovar(self, proposta_id: str) -> RespostaSaida:
        proposta = self._proposta_pendente(proposta_id)
        if self._calendario is None:
            raise ErroProposta("Google Calendar não configurado.", 503)

        criados = []
        for evento in proposta.eventos:
            try:
                criados.append(await self._calendario.criar_evento(evento))
            except ErroCalendario as erro:
                if criados:
                    proposta.eventos = proposta.eventos[len(criados) :]
                    raise ErroProposta(
                        f"Criei {len(criados)} evento(s), mas parei no “{evento.titulo}”: {erro}",
                        502,
                    ) from erro
                raise ErroProposta(str(erro), 502) from erro

        proposta.status = "aprovada"
        nomes = ", ".join(f"“{c.titulo}”" for c in criados)
        plural = "eventos" if len(criados) > 1 else "evento"
        return RespostaSaida(
            texto=f"Pronto! Coloquei {len(criados)} {plural} na agenda: {nomes}. ✅"
        )

    def recusar(self, proposta_id: str) -> RespostaSaida:
        proposta = self._proposta_pendente(proposta_id)
        proposta.status = "recusada"
        return RespostaSaida(texto="Beleza, descartei. Se quiser, me fala de outro jeito.")

    def _proposta_pendente(self, proposta_id: str):
        proposta = self._propostas.obter(proposta_id)
        if proposta is None:
            raise ErroProposta("Proposta não encontrada ou expirada.", 404)
        if proposta.status != "pendente":
            raise ErroProposta(f"Essa proposta já foi {proposta.status}.", 409)
        return proposta

    async def _eventos_existentes(
        self, extraidos, agora
    ) -> tuple[list[EventoExistente], str | None]:
        """Busca a agenda no intervalo dos eventos propostos para checar conflitos."""
        if self._calendario is None:
            return [], "Não consegui checar conflitos (Google Calendar não configurado)."
        datas = []
        for e in extraidos:
            try:
                datas.append(datetime.fromisoformat(e.inicio).replace(tzinfo=self._fuso))
            except ValueError:
                continue
        if not datas:
            return [], None
        inicio = min(datas) - timedelta(hours=1)
        fim = max(datas) + timedelta(hours=13)
        try:
            return await self._calendario.listar_eventos(inicio, fim), None
        except ErroCalendario as erro:
            logger.warning("Sem checagem de conflitos: %s", erro)
            return [], f"Não consegui checar conflitos: {erro}"
