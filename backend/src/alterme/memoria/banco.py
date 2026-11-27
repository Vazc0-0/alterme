"""Conexão com o banco.

DATABASE_URL padrão: SQLite em backend/alterme.db. Em produção, uma URL do Postgres (Neon).
"""

from sqlalchemy import Engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, create_engine

# Importa as tabelas para registrá-las no metadata antes do create_all
from alterme.memoria import tabelas  # noqa: F401


def normalizar_url(url: str) -> str:
    """A Neon entrega 'postgresql://…'; o SQLAlchemy precisa saber que o driver é o psycopg 3."""
    for prefixo in ("postgres://", "postgresql://"):
        if url.startswith(prefixo):
            return "postgresql+psycopg://" + url[len(prefixo) :]
    return url


def criar_banco(url: str) -> Engine:
    url = normalizar_url(url)
    opcoes: dict = {}
    if url.startswith("sqlite"):
        opcoes["connect_args"] = {"check_same_thread": False}
        if url in ("sqlite://", "sqlite:///:memory:"):
            # Banco em memória (testes): uma conexão só, compartilhada
            opcoes["poolclass"] = StaticPool
    else:
        # Postgres serverless (Neon) derruba conexões ociosas: testa antes de usar
        opcoes["pool_pre_ping"] = True
        opcoes["pool_recycle"] = 300
    engine = create_engine(url, **opcoes)
    SQLModel.metadata.create_all(engine)
    return engine
