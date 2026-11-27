"""Tabelas do banco (SQLModel). Funcionam igual em SQLite (local) e Postgres (Neon)."""

from datetime import UTC, date, datetime

from sqlmodel import Field, SQLModel


def _agora() -> datetime:
    return datetime.now(UTC)


class TarefaDB(SQLModel, table=True):
    __tablename__ = "tarefas"

    id: int | None = Field(default=None, primary_key=True)
    titulo: str
    categoria: str = Field(default="pessoal", index=True)
    prazo: date | None = Field(default=None, index=True)
    prioridade: str = "media"
    status: str = Field(default="pendente", index=True)
    criada_em: datetime = Field(default_factory=_agora)
    concluida_em: datetime | None = None


class PropostaDB(SQLModel, table=True):
    __tablename__ = "propostas"

    id: str = Field(primary_key=True)
    tipo: str
    status: str = Field(default="pendente", index=True)
    dados: str  # eventos propostos, em JSON
    criada_em: datetime = Field(default_factory=_agora)


class AulaDB(SQLModel, table=True):
    __tablename__ = "aulas"

    id: int | None = Field(default=None, primary_key=True)
    disciplina: str = Field(index=True)
    dia_semana: int = Field(index=True)  # 0 = segunda … 6 = domingo
    inicio: str  # "HH:MM"
    fim: str
    local: str | None = None
    criada_em: datetime = Field(default_factory=_agora)


class AvaliacaoDB(SQLModel, table=True):
    __tablename__ = "avaliacoes"

    id: int | None = Field(default=None, primary_key=True)
    disciplina: str = Field(index=True)
    tipo: str  # prova | trabalho | entrega | seminario | outro
    data: date = Field(index=True)
    hora: str | None = None
    descricao: str | None = None
    status: str = Field(default="pendente", index=True)
    tarefa_id: int | None = None
    criada_em: datetime = Field(default_factory=_agora)


class MetaEstudoDB(SQLModel, table=True):
    __tablename__ = "metas_estudo"

    id: int | None = Field(default=None, primary_key=True)
    titulo: str
    horas_semana: float = 3.0
    prazo: date | None = None
    status: str = Field(default="ativa", index=True)
    criada_em: datetime = Field(default_factory=_agora)


class SessaoEstudoDB(SQLModel, table=True):
    __tablename__ = "sessoes_estudo"

    id: int | None = Field(default=None, primary_key=True)
    meta_id: int = Field(index=True)
    data: date = Field(index=True)
    minutos: int
    criada_em: datetime = Field(default_factory=_agora)


class PerfilDB(SQLModel, table=True):
    __tablename__ = "perfil"

    id: int = Field(default=1, primary_key=True)  # uso pessoal: um perfil só
    avatar: str  # Avatar em JSON
    atualizado_em: datetime = Field(default_factory=_agora)


class AbaDB(SQLModel, table=True):
    """Aba criada pelo usuário (ex.: lista de compras, futebol)."""

    __tablename__ = "abas"

    id: int | None = Field(default=None, primary_key=True)
    nome: str
    tipo: str = "lista"  # lista (itens com check) | notas (texto livre)
    icone: str = "estrela"
    cor: str = "ciano"
    ordem: int = 0
    criada_em: datetime = Field(default_factory=_agora)


class ItemAbaDB(SQLModel, table=True):
    __tablename__ = "itens_aba"

    id: int | None = Field(default=None, primary_key=True)
    aba_id: int = Field(index=True)
    texto: str
    feito: bool = False
    criado_em: datetime = Field(default_factory=_agora)
