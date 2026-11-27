"""API HTTP do AlterMe, consumida pelo app Android.

- GET  /health                          → checagem de saúde (pública)
- POST /v1/mensagens                    → envia uma mensagem e recebe resposta (+ proposta)
- POST /v1/propostas/{id}/aprovar       → cria no Google Calendar o que foi proposto
- POST /v1/propostas/{id}/recusar       → descarta a proposta
- POST /v1/audio                        → envia uma mensagem de voz (transcrita pelo Gemini)
- GET  /v1/faculdade                    → grade de aulas + próximas avaliações
- GET  /v1/hoje                         → agenda de hoje + tarefas pendentes
- GET  /v1/tarefas                      → tarefas pendentes
- POST /v1/tarefas/{id}/concluir        → marca uma tarefa como feita

Docs interativas em /docs.  Uso local:  uvicorn alterme.api.main:app --reload
"""

import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from alterme import __version__
from alterme.api.auth import exigir_token
from alterme.api.dependencias import obter_nucleo
from alterme.config import get_settings
from alterme.nucleo import Hoje, MensagemEntrada, RespostaSaida, Tarefa
from alterme.nucleo.modelos import Faculdade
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


TAMANHO_MAXIMO_AUDIO = 10 * 1024 * 1024  # 10 MB ≈ alguns minutos de voz
# Nomes que alguns aparelhos usam para o mesmo formato que o Gemini conhece
MIME_EQUIVALENTE = {
    "audio/x-m4a": "audio/mp4",
    "audio/m4a": "audio/mp4",
    "audio/x-wav": "audio/wav",
}


@app.post("/v1/audio", response_model=RespostaSaida, dependencies=autenticado, tags=["mensagens"])
async def enviar_audio(nucleo: NucleoDep, arquivo: Annotated[UploadFile, File()]) -> RespostaSaida:
    mime = (arquivo.content_type or "").split(";")[0].strip().lower()
    mime = MIME_EQUIVALENTE.get(mime, mime)
    if not (mime.startswith("audio/") or mime == "video/webm"):
        raise HTTPException(415, f"Envie um arquivo de áudio (recebi '{mime or 'desconhecido'}').")
    if mime == "video/webm":
        mime = "audio/webm"  # o Chrome às vezes rotula a gravação de voz assim

    audio = await arquivo.read(TAMANHO_MAXIMO_AUDIO + 1)
    if len(audio) > TAMANHO_MAXIMO_AUDIO:
        raise HTTPException(413, "Áudio grande demais (máximo 10 MB).")
    if not audio:
        raise HTTPException(400, "O áudio chegou vazio.")

    return await nucleo.processar_audio(
        audio=audio, mime_type=mime, usuario_id="gabriel", recebida_em=datetime.now(UTC)
    )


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


@app.get("/v1/faculdade", response_model=Faculdade, dependencies=autenticado, tags=["faculdade"])
async def faculdade(nucleo: NucleoDep) -> Faculdade:
    return nucleo.faculdade()
