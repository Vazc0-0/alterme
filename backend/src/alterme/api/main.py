"""API HTTP do AlterMe, consumida pelo app Android.

- GET  /health                          → checagem de saúde (pública)
- POST /v1/mensagens                    → envia uma mensagem e recebe resposta (+ proposta)
- POST /v1/propostas/{id}/aprovar       → cria no Google Calendar o que foi proposto
- POST /v1/propostas/{id}/recusar       → descarta a proposta
- POST /v1/audio                        → envia uma mensagem de voz (transcrita pelo Gemini)
- GET  /v1/faculdade                    → grade de aulas + próximas avaliações
- GET  /v1/estudos                      → progresso, nível/XP e blocos sugeridos
- GET  /v1/perfil                       → personagem (avatar) + nível/XP/sequência
- PUT  /v1/perfil/avatar                → salva o personagem
- GET/POST /v1/abas · PATCH/DELETE /v1/abas/{id} → abas criadas pelo usuário
- GET  /v1/abas/{id} · POST /v1/abas/{id}/itens · PATCH/DELETE …/itens/{item} → itens
- POST /v1/abas/{id}/limpar             → apaga os itens já marcados
- GET  /v1/metricas                     → chamadas, erros e tempos (HTTP, agentes, modelos)
- GET  /v1/hoje                         → agenda de hoje + tarefas pendentes
- GET  /v1/tarefas                      → tarefas pendentes
- POST /v1/tarefas/{id}/concluir        → marca uma tarefa como feita

Docs interativas em /docs.  Uso local:  uvicorn alterme.api.main:app --reload
"""

import logging
import time
import uuid
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from alterme import __version__
from alterme.api.auth import exigir_token
from alterme.api.dependencias import obter_nucleo
from alterme.config import get_settings
from alterme.nucleo import Hoje, MensagemEntrada, RespostaSaida, Tarefa
from alterme.nucleo.modelos import (
    Aba,
    AbaComItens,
    Avatar,
    EdicaoAba,
    EdicaoItem,
    Faculdade,
    ItemAba,
    NovaAba,
    NovoItem,
    PainelEstudos,
    Perfil,
)
from alterme.nucleo.processador import ErroProposta, Nucleo
from alterme.observabilidade import configurar_logs, metricas

configurar_logs(get_settings().log_formato)
logger = logging.getLogger("alterme.http")

_settings = get_settings()
_producao = _settings.ambiente == "prod"
# Em produção, a documentação interativa fica desligada (menos superfície exposta)
app = FastAPI(
    title="AlterMe API",
    version=__version__,
    docs_url=None if _producao else "/docs",
    redoc_url=None,
    openapi_url=None if _producao else "/openapi.json",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origens,
    # Em desenvolvimento, aceita o app web em qualquer porta local (8081, 8082, 19006…)
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?"
    if _settings.ambiente == "dev"
    else None,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def medir_requisicao(request: Request, chamar_proximo):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    inicio = time.perf_counter()
    status = 500
    try:
        resposta = await chamar_proximo(request)
        status = resposta.status_code
        resposta.headers["X-Request-ID"] = request_id
        return resposta
    finally:
        ms = (time.perf_counter() - inicio) * 1000
        rota = request.scope.get("route")
        nome = f"{request.method} {getattr(rota, 'path', request.url.path)}"
        if request.method != "OPTIONS":
            metricas.registrar("http", nome, ms, erro=status >= 500)
        logger.info(
            "%s → %s em %.0f ms",
            nome,
            status,
            ms,
            extra={"request_id": request_id, "rota": nome, "status": status, "ms": round(ms)},
        )


NucleoDep = Annotated[Nucleo, Depends(obter_nucleo)]


@app.exception_handler(ErroProposta)
async def erro_do_nucleo(_: Request, erro: ErroProposta) -> JSONResponse:
    return JSONResponse({"detail": str(erro)}, status_code=erro.status)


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


@app.get("/v1/estudos", response_model=PainelEstudos, dependencies=autenticado, tags=["estudos"])
async def estudos(nucleo: NucleoDep) -> PainelEstudos:
    return await nucleo.painel_estudos()


@app.get("/v1/perfil", response_model=Perfil, dependencies=autenticado, tags=["perfil"])
async def perfil(nucleo: NucleoDep) -> Perfil:
    return nucleo.perfil()


@app.put("/v1/perfil/avatar", response_model=Perfil, dependencies=autenticado, tags=["perfil"])
async def salvar_avatar(avatar: Avatar, nucleo: NucleoDep) -> Perfil:
    return nucleo.salvar_avatar(avatar)


@app.get("/v1/abas", response_model=list[Aba], dependencies=autenticado, tags=["abas"])
async def listar_abas(nucleo: NucleoDep) -> list[Aba]:
    return nucleo.listar_abas()


@app.post("/v1/abas", response_model=Aba, status_code=201, dependencies=autenticado, tags=["abas"])
async def criar_aba(nova: NovaAba, nucleo: NucleoDep) -> Aba:
    return nucleo.criar_aba(nova)


@app.get("/v1/abas/{aba_id}", response_model=AbaComItens, dependencies=autenticado, tags=["abas"])
async def ver_aba(aba_id: int, nucleo: NucleoDep) -> AbaComItens:
    return nucleo.aba(aba_id)


@app.patch("/v1/abas/{aba_id}", response_model=Aba, dependencies=autenticado, tags=["abas"])
async def editar_aba(aba_id: int, edicao: EdicaoAba, nucleo: NucleoDep) -> Aba:
    return nucleo.editar_aba(aba_id, edicao)


@app.delete("/v1/abas/{aba_id}", status_code=204, dependencies=autenticado, tags=["abas"])
async def apagar_aba(aba_id: int, nucleo: NucleoDep) -> Response:
    nucleo.apagar_aba(aba_id)
    return Response(status_code=204)


@app.post(
    "/v1/abas/{aba_id}/itens",
    response_model=ItemAba,
    status_code=201,
    dependencies=autenticado,
    tags=["abas"],
)
async def adicionar_item(aba_id: int, novo: NovoItem, nucleo: NucleoDep) -> ItemAba:
    return nucleo.adicionar_item(aba_id, novo.texto)


@app.patch(
    "/v1/abas/{aba_id}/itens/{item_id}",
    response_model=ItemAba,
    dependencies=autenticado,
    tags=["abas"],
)
async def editar_item(aba_id: int, item_id: int, edicao: EdicaoItem, nucleo: NucleoDep) -> ItemAba:
    return nucleo.editar_item(aba_id, item_id, edicao)


@app.delete(
    "/v1/abas/{aba_id}/itens/{item_id}", status_code=204, dependencies=autenticado, tags=["abas"]
)
async def apagar_item(aba_id: int, item_id: int, nucleo: NucleoDep) -> Response:
    nucleo.apagar_item(aba_id, item_id)
    return Response(status_code=204)


@app.post(
    "/v1/abas/{aba_id}/limpar", response_model=AbaComItens, dependencies=autenticado, tags=["abas"]
)
async def limpar_feitos(aba_id: int, nucleo: NucleoDep) -> AbaComItens:
    return nucleo.limpar_feitos(aba_id)


@app.get("/v1/metricas", dependencies=autenticado, tags=["infra"])
async def ver_metricas() -> dict:
    return metricas.painel()
