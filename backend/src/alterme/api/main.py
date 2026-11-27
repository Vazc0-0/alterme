"""API HTTP do AlterMe, consumida pelo app Android.

- GET  /health                          → checagem de saúde (pública)
- POST /v1/mensagens                    → envia uma mensagem e recebe resposta (+ proposta)
- POST /v1/propostas/{id}/aprovar       → cria no Google Calendar o que foi proposto
- POST /v1/propostas/{id}/recusar       → descarta a proposta
- GET  /v1/hoje                         → agenda de hoje + tarefas pendentes
- GET  /v1/tarefas                      → tarefas pendentes
- POST /v1/tarefas/{id}/concluir        → marca uma tarefa como feita

Docs interativas em /docs.  Uso local:  uvicorn alterme.api.main:app --reload
"""

import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from alterme import __version__
from alterme.api.auth import exigir_token
from alterme.api.dependencias import obter_nucleo
from alterme.config import get_settings
from alterme.nucleo import Hoje, MensagemEntrada, RespostaSaida, Tarefa
from alterme.nucleo.processador import ErroProposta, Nucleo

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

app = FastAPI(title="AlterMe API", version=__version__)
_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origens,
    # Em desenvolvimento, aceita o app web em qualquer porta local (8081, 8082, 19006…)
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?"
    if _settings.ambiente == "dev"
    else None,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

NucleoDep = Annotated[Nucleo, Depends(obter_nucleo)]
autenticado = [Depends(exigir_token)]


class NovaMensagem(BaseModel):
    texto: str = Field(min_length=1, max_length=4000, examples=["reunião amanhã às 10h"])


@app.get("/health", tags=["infra"])
async def health() -> dict[str, str]:
    return {"status": "ok", "versao": __version__}


@app.post(
    "/v1/mensagens", response_model=RespostaSaida, dependencies=autenticado, tags=["mensagens"]
)
async def enviar_mensagem(corpo: NovaMensagem, nucleo: NucleoDep) -> RespostaSaida:
    entrada = MensagemEntrada(
        canal="app",
        usuario_id="gabriel",
        texto=corpo.texto,
        recebida_em=datetime.now(UTC),
    )
    return await nucleo.processar(entrada)


@app.post(
    "/v1/propostas/{proposta_id}/aprovar",
    response_model=RespostaSaida,
    dependencies=autenticado,
    tags=["propostas"],
)
async def aprovar_proposta(proposta_id: str, nucleo: NucleoDep) -> RespostaSaida:
    try:
        return await nucleo.aprovar(proposta_id)
    except ErroProposta as erro:
        raise HTTPException(erro.status, str(erro)) from erro


@app.post(
    "/v1/propostas/{proposta_id}/recusar",
    response_model=RespostaSaida,
    dependencies=autenticado,
    tags=["propostas"],
)
async def recusar_proposta(proposta_id: str, nucleo: NucleoDep) -> RespostaSaida:
    try:
        return nucleo.recusar(proposta_id)
    except ErroProposta as erro:
        raise HTTPException(erro.status, str(erro)) from erro


@app.get("/v1/hoje", response_model=Hoje, dependencies=autenticado, tags=["hoje"])
async def hoje(nucleo: NucleoDep) -> Hoje:
    return await nucleo.hoje()


@app.get("/v1/tarefas", response_model=list[Tarefa], dependencies=autenticado, tags=["tarefas"])
async def listar_tarefas(nucleo: NucleoDep) -> list[Tarefa]:
    return nucleo.tarefas_pendentes()


@app.post(
    "/v1/tarefas/{tarefa_id}/concluir",
    response_model=Tarefa,
    dependencies=autenticado,
    tags=["tarefas"],
)
async def concluir_tarefa(tarefa_id: int, nucleo: NucleoDep) -> Tarefa:
    try:
        return nucleo.concluir_tarefa(tarefa_id)
    except ErroProposta as erro:
        raise HTTPException(erro.status, str(erro)) from erro
