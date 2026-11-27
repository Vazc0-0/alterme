"""Acesso ao Google Calendar.

`Calendario` é o contrato usado pelo núcleo; `CalendarioGoogle` é a implementação
real. Nos testes usamos uma versão falsa, sem rede.
"""

import asyncio
import base64
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel

from alterme.nucleo.modelos import EventoProposto

logger = logging.getLogger(__name__)

ESCOPOS = ["https://www.googleapis.com/auth/calendar.events"]
COMANDO_AUTORIZAR = "python -m alterme.ferramentas.autorizar_google"


class ErroCalendario(Exception):
    """Falha ao falar com o Google Calendar."""


class EventoExistente(BaseModel):
    titulo: str
    inicio: datetime
    fim: datetime


class EventoCriado(BaseModel):
    id: str
    titulo: str
    link: str | None = None


class Calendario(Protocol):
    async def listar_eventos(self, inicio: datetime, fim: datetime) -> list[EventoExistente]: ...

    async def criar_evento(self, evento: EventoProposto) -> EventoCriado: ...


def ler_token_json(valor: str) -> dict:
    """Aceita o conteúdo do token.json puro ou em base64 (mais fácil de passar no terminal)."""
    valor = valor.strip()
    if not valor.startswith("{"):
        valor = base64.b64decode(valor).decode("utf-8")
    return json.loads(valor)


def carregar_credenciais(arquivo_token: Path, token_json: str = ""):
    """Lê o token (arquivo local ou variável GOOGLE_TOKEN_JSON na nuvem) e renova se vencido."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if arquivo_token.exists():
        credenciais = Credentials.from_authorized_user_file(str(arquivo_token), ESCOPOS)
    elif token_json:
        try:
            credenciais = Credentials.from_authorized_user_info(ler_token_json(token_json), ESCOPOS)
        except (ValueError, json.JSONDecodeError) as erro:
            raise ErroCalendario("GOOGLE_TOKEN_JSON inválido.") from erro
        arquivo_token = None  # na nuvem não há arquivo para regravar
    else:
        raise ErroCalendario(f"Google Calendar ainda não autorizado. Rode: {COMANDO_AUTORIZAR}")
    if not credenciais.valid:
        if (credenciais.expired or not credenciais.token) and credenciais.refresh_token:
            try:
                credenciais.refresh(Request())
            except Exception as erro:  # noqa: BLE001 - qualquer falha de renovação
                raise ErroCalendario(
                    f"A autorização do Google expirou. Rode de novo: {COMANDO_AUTORIZAR}"
                ) from erro
            if arquivo_token is not None:
                arquivo_token.write_text(credenciais.to_json(), encoding="utf-8")
        else:
            raise ErroCalendario(f"Token do Google inválido. Rode: {COMANDO_AUTORIZAR}")
    return credenciais


def _ler_data(valor: dict, fuso) -> datetime:
    if "dateTime" in valor:
        return datetime.fromisoformat(valor["dateTime"])
    # Evento de dia inteiro: só tem "date"
    return datetime.fromisoformat(valor["date"]).replace(tzinfo=fuso)


class CalendarioGoogle:
    def __init__(
        self, *, arquivo_token: Path, calendario_id: str, fuso, token_json: str = ""
    ) -> None:
        self._arquivo_token = arquivo_token
        self._token_json = token_json
        self._credenciais = None
        self._calendario_id = calendario_id
        self._fuso = fuso

    def _servico(self):
        from googleapiclient.discovery import build

        # Guarda as credenciais renovadas em memória (na nuvem não dá para regravar o arquivo)
        if self._credenciais is None or not self._credenciais.valid:
            self._credenciais = carregar_credenciais(self._arquivo_token, self._token_json)
        return build("calendar", "v3", credentials=self._credenciais, cache_discovery=False)

    async def listar_eventos(self, inicio: datetime, fim: datetime) -> list[EventoExistente]:
        def _listar() -> list[EventoExistente]:
            resposta = (
                self._servico()
                .events()
                .list(
                    calendarId=self._calendario_id,
                    timeMin=inicio.isoformat(),
                    timeMax=fim.isoformat(),
                    singleEvents=True,
                    orderBy="startTime",
                    maxResults=100,
                )
                .execute()
            )
            return [
                EventoExistente(
                    titulo=item.get("summary", "(sem título)"),
                    inicio=_ler_data(item["start"], self._fuso),
                    fim=_ler_data(item["end"], self._fuso),
                )
                for item in resposta.get("items", [])
                if item.get("status") != "cancelled"
            ]

        return await self._executar(_listar)

    async def criar_evento(self, evento: EventoProposto) -> EventoCriado:
        fuso = getattr(self._fuso, "key", None)
        inicio = {"dateTime": evento.inicio.isoformat()}
        fim = {"dateTime": evento.fim.isoformat()}
        if fuso:
            # O Google exige o fuso pelo nome em eventos que se repetem
            inicio["timeZone"] = fim["timeZone"] = fuso
        corpo = {
            "summary": evento.titulo,
            "start": inicio,
            "end": fim,
            "reminders": {
                "useDefault": False,
                "overrides": [{"method": "popup", "minutes": evento.lembrete_minutos}],
            },
        }
        if evento.local:
            corpo["location"] = evento.local
        if evento.recorrencia:
            corpo["recurrence"] = [f"RRULE:{evento.recorrencia}"]

        def _criar() -> EventoCriado:
            criado = (
                self._servico()
                .events()
                .insert(calendarId=self._calendario_id, body=corpo)
                .execute()
            )
            return EventoCriado(id=criado["id"], titulo=evento.titulo, link=criado.get("htmlLink"))

        return await self._executar(_criar)

    async def _executar(self, funcao):
        try:
            # A biblioteca do Google é síncrona: roda em outra thread para não travar a API.
            return await asyncio.to_thread(funcao)
        except ErroCalendario:
            raise
        except Exception as erro:  # noqa: BLE001
            logger.warning("Erro no Google Calendar: %s", erro)
            raise ErroCalendario("Não consegui falar com o Google Calendar.") from erro
