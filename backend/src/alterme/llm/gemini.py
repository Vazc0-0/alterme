"""Implementação do `ModeloEstruturado` com a API do Gemini (google-genai).

Tenta o modelo principal e, se ele estiver sobrecarregado (503), sem cota (429)
ou indisponível para a conta (404), passa para os modelos de reserva, na ordem.
"""

import logging
from typing import TypeVar

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from alterme.llm.base import ErroLLM

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

# Erros em que vale a pena tentar outro modelo
CODIGOS_PARA_TROCAR = {404, 429, 500, 503}


class ModeloGemini:
    def __init__(self, *, api_key: str, modelos: list[str], cliente=None) -> None:
        if not api_key and cliente is None:
            raise ErroLLM("GEMINI_API_KEY não configurada no .env.")
        if not modelos:
            raise ErroLLM("Nenhum modelo do Gemini configurado (GEMINI_MODELO).")
        self._cliente = cliente or genai.Client(api_key=api_key)
        self._modelos = list(dict.fromkeys(modelos))  # sem repetidos, mantendo a ordem

    async def gerar(self, *, instrucoes: str, mensagem: str, esquema: type[T]) -> T:
        config = types.GenerateContentConfig(
            system_instruction=instrucoes,
            response_mime_type="application/json",
            response_schema=esquema,
            temperature=0.1,
        )
        ultimo_codigo: int | None = None
        for modelo in self._modelos:
            try:
                resposta = await self._cliente.aio.models.generate_content(
                    model=modelo, contents=mensagem, config=config
                )
            except errors.APIError as erro:
                ultimo_codigo = getattr(erro, "code", None)
                if ultimo_codigo in CODIGOS_PARA_TROCAR:
                    logger.warning(
                        "Gemini %s falhou (%s); tentando o próximo.", modelo, ultimo_codigo
                    )
                    continue
                logger.warning("Gemini recusou a chamada: %s", erro)
                raise ErroLLM("O Gemini recusou a chamada. Confira a GEMINI_API_KEY.") from erro
            return self._converter(resposta, esquema)

        if ultimo_codigo == 429:
            raise ErroLLM("Limite gratuito do Gemini atingido. Tente de novo em instantes.")
        raise ErroLLM("Os modelos do Gemini estão sobrecarregados agora. Tente de novo já já.")

    @staticmethod
    def _converter(resposta, esquema: type[T]) -> T:
        if isinstance(resposta.parsed, esquema):
            return resposta.parsed
        try:
            return esquema.model_validate_json(resposta.text or "")
        except ValidationError as erro:
            logger.warning("Resposta fora do formato: %s", resposta.text)
            raise ErroLLM("O modelo respondeu num formato inesperado.") from erro
