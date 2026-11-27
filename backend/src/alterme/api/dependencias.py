"""Monta o núcleo com as peças reais (Gemini, Google Calendar).

Nos testes, `obter_nucleo` é substituído por um núcleo com peças falsas.
"""

import logging
from functools import lru_cache

from alterme.agentes.agenda import AgenteAgenda
from alterme.config import get_settings
from alterme.ferramentas.calendario import CalendarioGoogle
from alterme.llm import ErroLLM
from alterme.llm.gemini import ModeloGemini
from alterme.nucleo.processador import Nucleo
from alterme.nucleo.propostas import RepositorioPropostas

logger = logging.getLogger(__name__)


@lru_cache
def obter_nucleo() -> Nucleo:
    settings = get_settings()

    agente = None
    try:
        agente = AgenteAgenda(
            ModeloGemini(
                api_key=settings.gemini_api_key,
                modelos=[settings.gemini_modelo, *settings.gemini_modelos_reserva],
            )
        )
    except ErroLLM as erro:
        logger.warning("Agente de Agenda desativado: %s", erro)

    calendario = CalendarioGoogle(
        arquivo_token=settings.google_token,
        calendario_id=settings.google_calendario_id,
        fuso=settings.fuso,
    )
    return Nucleo(
        agente_agenda=agente,
        calendario=calendario,
        propostas=RepositorioPropostas(),
        fuso=settings.fuso,
    )
