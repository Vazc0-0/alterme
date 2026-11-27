"""Configuração central, lida de variáveis de ambiente (ou do arquivo .env)."""

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Annotated
from zoneinfo import ZoneInfo

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# Pasta backend/ (src/alterme/config.py -> sobe 3 níveis). O .env é lido daqui,
# não importa de qual pasta o servidor seja iniciado.
PASTA_BACKEND = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PASTA_BACKEND / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    ambiente: str = Field(default="dev", description="dev | prod")
    log_formato: str = Field(default="texto", description="texto | json")
    fuso_horario: str = "America/Sao_Paulo"

    # Token que o app envia no header Authorization: Bearer <token>.
    # Projeto de um usuário só: um token longo e aleatório basta por enquanto.
    api_token: str = ""

    # Origens de navegador autorizadas a chamar a API (CORS).
    # O app nativo não precisa disso; serve para testar o app no navegador (Expo web).
    cors_origens: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:8081"]
    )

    # LLM (Google AI Studio, plano gratuito)
    gemini_api_key: str = ""
    gemini_modelo: str = "gemini-flash-latest"
    # Usados em ordem quando o principal está sobrecarregado ou sem cota
    gemini_modelos_reserva: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["gemini-flash-lite-latest", "gemini-3.5-flash-lite"]
    )

    # Banco de dados: SQLite local por padrão; em produção, URL do Postgres (Neon)
    database_url: str = f"sqlite:///{(PASTA_BACKEND / 'alterme.db').as_posix()}"

    # Até quando as aulas se repetem na agenda (padrão: 20/12 ou 30/06)
    fim_semestre: date | None = None

    # Quando dá para estudar (0=segunda … 6=domingo). Ex.: "0-4=19:00-23:00;5-6=09:00-12:00"
    estudo_janelas: str = "0-4=06:30-08:00,19:00-23:00;5-6=09:00-12:00,14:00-18:00"

    # Google Calendar (OAuth de app para computador)
    google_credenciais: Path = PASTA_BACKEND / "credentials.json"
    google_token: Path = PASTA_BACKEND / "token.json"
    google_calendario_id: str = "primary"
    # Na nuvem: conteúdo do token.json (puro ou em base64), já que lá não há arquivo
    google_token_json: str = ""

    @field_validator("cors_origens", "gemini_modelos_reserva", mode="before")
    @classmethod
    def _separar_origens(cls, valor: object) -> object:
        if isinstance(valor, str):
            return [parte.strip() for parte in valor.split(",") if parte.strip()]
        return valor

    @property
    def fuso(self) -> ZoneInfo:
        return ZoneInfo(self.fuso_horario)


@lru_cache
def get_settings() -> Settings:
    return Settings()
