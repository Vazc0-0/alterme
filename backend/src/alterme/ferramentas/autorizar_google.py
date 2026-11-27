"""Autoriza o AlterMe a usar o seu Google Calendar (rodar uma vez).

Uso (na pasta backend, com o .venv ativo):
    python -m alterme.ferramentas.autorizar_google

Abre o navegador para você entrar na conta Google e salva o token em backend/token.json.
"""

import sys

from alterme.config import get_settings
from alterme.ferramentas.calendario import ESCOPOS


def main() -> None:
    from google_auth_oauthlib.flow import InstalledAppFlow

    settings = get_settings()
    if not settings.google_credenciais.exists():
        sys.exit(
            f"Não achei {settings.google_credenciais}.\n"
            "Baixe o JSON do cliente OAuth no Google Cloud e salve com esse nome."
        )

    fluxo = InstalledAppFlow.from_client_secrets_file(str(settings.google_credenciais), ESCOPOS)
    credenciais = fluxo.run_local_server(port=0, prompt="consent")
    settings.google_token.write_text(credenciais.to_json(), encoding="utf-8")
    print(f"Pronto! Token salvo em {settings.google_token}")


if __name__ == "__main__":
    main()
