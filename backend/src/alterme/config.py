"""Configuração central, lida de variáveis de ambiente (ou do arquivo .env)."""

from functools import lru_cache
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ambiente: str = Field(default="dev", description="dev | prod")
    fuso_horario: str = "America/Sao_Paulo"

    # Token que o app envia no header Authorization: Bearer <token>.
    # Projeto de um usuário só: um token longo e aleatório basta na v0.1.
    api_token: str = ""

    # Origens de navegador autorizadas a chamar a API (CORS).
    # O app nativo não precisa disso; serve para testar o app no navegador (Expo web).
    cors_origens: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:8081"]
    )

    @field_validator("cors_origens", mode="before")
    @classmethod
    def _separar_origens(cls, valor: object) -> object:
        if isinstance(valor, str):
            return [parte.strip() for parte in valor.split(",") if parte.strip()]
        return valor


@lru_cache
def get_settings() -> Settings:
    return Settings()
