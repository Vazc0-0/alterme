"""API HTTP do AlterMe, consumida pelo app Android.

- GET  /health          → checagem de saúde (pública)
- POST /v1/mensagens    → envia uma mensagem ao AlterMe e recebe a resposta (autenticada)

Docs interativas em /docs.  Uso local:  uvicorn alterme.api.main:app --reload
"""

from datetime import UTC, datetime

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from alterme import __version__
from alterme.api.auth import exigir_token
from alterme.config import get_settings
from alterme.nucleo import MensagemEntrada, RespostaSaida, processar_mensagem

app = FastAPI(title="AlterMe API", version=__version__)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origens,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


class NovaMensagem(BaseModel):
    texto: str = Field(min_length=1, max_length=4000, examples=["reunião amanhã às 10h"])


@app.get("/health", tags=["infra"])
async def health() -> dict[str, str]:
    return {"status": "ok", "versao": __version__}


@app.post(
    "/v1/mensagens",
    response_model=RespostaSaida,
    dependencies=[Depends(exigir_token)],
    tags=["mensagens"],
)
async def enviar_mensagem(corpo: NovaMensagem) -> RespostaSaida:
    entrada = MensagemEntrada(
        canal="app",
        usuario_id="gabriel",
        texto=corpo.texto,
        recebida_em=datetime.now(UTC),
    )
    return await processar_mensagem(entrada)
