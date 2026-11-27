"""Conexão com o banco.

DATABASE_URL padrão: SQLite em backend/alterme.db. Em produção, uma URL do Postgres (Neon).
"""

from sqlalchemy import Engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, create_engine

# Importa as tabelas para registrá-las no metadata antes do create_all
from alterme.memoria import tabelas  # noqa: F401


def criar_banco(url: str) -> Engine:
    opcoes: dict = {}
    if url.startswith("sqlite"):
        opcoes["connect_args"] = {"check_same_thread": False}
        if url in ("sqlite://", "sqlite:///:memory:"):
            # Banco em memória (testes): uma conexão só, compartilhada
            opcoes["poolclass"] = StaticPool
    engine = create_engine(url, **opcoes)
    SQLModel.metadata.create_all(engine)
    return engine
