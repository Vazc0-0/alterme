"""Monta o núcleo com as peças reais (Gemini, Google Calendar, banco).

Nos testes, `obter_nucleo` é substituído por um núcleo com peças falsas.
"""

import logging
from functools import lru_cache

from alterme.config import get_settings
from alterme.ferramentas.calendario import CalendarioGoogle
from alterme.llm import ErroLLM
from alterme.llm.gemini import ModeloGemini
from alterme.memoria import (
    RepositorioAbas,
    RepositorioEstudos,
    RepositorioFaculdade,
    RepositorioPerfil,
    RepositorioPropostas,
    RepositorioTarefas,
    criar_banco,
)
from alterme.nucleo.processador import Nucleo

logger = logging.getLogger(__name__)


@lru_cache
def obter_nucleo() -> Nucleo:
    settings = get_settings()

    modelo = None
    try:
        modelo = ModeloGemini(
            api_key=settings.gemini_api_key,
            modelos=[settings.gemini_modelo, *settings.gemini_modelos_reserva],
        )
    except ErroLLM as erro:
        logger.warning("Agentes desativados: %s", erro)

    engine = criar_banco(settings.database_url)
    calendario = CalendarioGoogle(
        arquivo_token=settings.google_token,
        calendario_id=settings.google_calendario_id,
        fuso=settings.fuso,
        token_json=settings.google_token_json,
    )
    return Nucleo(
        modelo=modelo,
        calendario=calendario,
        propostas=RepositorioPropostas(engine),
        tarefas=RepositorioTarefas(engine),
        faculdade=RepositorioFaculdade(engine),
        estudos=RepositorioEstudos(engine),
        perfil=RepositorioPerfil(engine),
        abas=RepositorioAbas(engine),
        janelas_estudo=settings.estudo_janelas,
        fuso=settings.fuso,
        fim_semestre=settings.fim_semestre,
        transcritor=modelo,  # o Gemini também transcreve áudio
    )
