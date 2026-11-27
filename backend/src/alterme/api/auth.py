"""Autenticação da API por token Bearer (usuário único)."""

import hmac
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from alterme.config import Settings, get_settings

_bearer = HTTPBearer(auto_error=False)


def exigir_token(
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> None:
    if not settings.api_token:
        # Falha fechada: sem token configurado, ninguém entra.
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "API_TOKEN não configurado")
    enviado = credenciais.credentials if credenciais else ""
    if not hmac.compare_digest(enviado, settings.api_token):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )
