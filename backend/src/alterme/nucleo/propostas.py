"""Guarda as propostas aguardando aprovação.

Na v0.2 fica em memória (some se o servidor reiniciar). Na v0.3 vai para o Postgres.
"""

import uuid
from datetime import UTC, datetime, timedelta

from alterme.nucleo.modelos import EventoProposto, Proposta

VALIDADE = timedelta(hours=24)


class RepositorioPropostas:
    def __init__(self) -> None:
        self._itens: dict[str, tuple[Proposta, datetime]] = {}

    def criar(self, eventos: list[EventoProposto]) -> Proposta:
        self._limpar_vencidas()
        proposta = Proposta(id=uuid.uuid4().hex, eventos=eventos)
        self._itens[proposta.id] = (proposta, datetime.now(UTC))
        return proposta

    def obter(self, proposta_id: str) -> Proposta | None:
        self._limpar_vencidas()
        item = self._itens.get(proposta_id)
        return item[0] if item else None

    def _limpar_vencidas(self) -> None:
        limite = datetime.now(UTC) - VALIDADE
        for chave in [k for k, (_, criada) in self._itens.items() if criada < limite]:
            del self._itens[chave]
