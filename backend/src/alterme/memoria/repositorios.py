"""Acesso ao banco. O resto do sistema só fala com estes repositórios."""

import json
import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Engine
from sqlmodel import Session, col, select

from alterme.memoria.tabelas import PropostaDB, TarefaDB
from alterme.nucleo.modelos import EventoProposto, Proposta, Tarefa

VALIDADE_PROPOSTA = timedelta(hours=24)


def _tarefa(db: TarefaDB) -> Tarefa:
    return Tarefa.model_validate(db, from_attributes=True)


class RepositorioTarefas:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def criar(self, *, titulo: str, categoria: str, prazo: date | None, prioridade: str) -> Tarefa:
        with Session(self._engine) as s:
            db = TarefaDB(titulo=titulo, categoria=categoria, prazo=prazo, prioridade=prioridade)
            s.add(db)
            s.commit()
            s.refresh(db)
            return _tarefa(db)

    def pendentes(self) -> list[Tarefa]:
        """Pendentes, com prazo mais próximo primeiro; sem prazo vão para o fim."""
        with Session(self._engine) as s:
            consulta = (
                select(TarefaDB)
                .where(TarefaDB.status == "pendente")
                .order_by(col(TarefaDB.prazo).is_(None), col(TarefaDB.prazo), col(TarefaDB.id))
            )
            return [_tarefa(t) for t in s.exec(consulta)]

    def obter(self, tarefa_id: int) -> Tarefa | None:
        with Session(self._engine) as s:
            db = s.get(TarefaDB, tarefa_id)
            return _tarefa(db) if db else None

    def concluir(self, tarefa_id: int) -> Tarefa | None:
        with Session(self._engine) as s:
            db = s.get(TarefaDB, tarefa_id)
            if db is None:
                return None
            if db.status != "concluida":
                db.status = "concluida"
                db.concluida_em = datetime.now(UTC)
                s.add(db)
                s.commit()
                s.refresh(db)
            return _tarefa(db)


class RepositorioPropostas:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def criar(self, eventos: list[EventoProposto]) -> Proposta:
        proposta = Proposta(id=uuid.uuid4().hex, eventos=eventos)
        with Session(self._engine) as s:
            s.add(
                PropostaDB(
                    id=proposta.id,
                    tipo=proposta.tipo,
                    status=proposta.status,
                    dados=json.dumps([e.model_dump(mode="json") for e in eventos]),
                )
            )
            s.commit()
        return proposta

    def obter(self, proposta_id: str) -> Proposta | None:
        with Session(self._engine) as s:
            db = s.get(PropostaDB, proposta_id)
            if db is None:
                return None
            criada = db.criada_em if db.criada_em.tzinfo else db.criada_em.replace(tzinfo=UTC)
            if db.status == "pendente" and criada < datetime.now(UTC) - VALIDADE_PROPOSTA:
                return None
            eventos = [EventoProposto.model_validate(e) for e in json.loads(db.dados)]
            return Proposta(id=db.id, tipo=db.tipo, status=db.status, eventos=eventos)

    def atualizar(self, proposta: Proposta) -> None:
        with Session(self._engine) as s:
            db = s.get(PropostaDB, proposta.id)
            if db is None:
                return
            db.status = proposta.status
            db.dados = json.dumps([e.model_dump(mode="json") for e in proposta.eventos])
            s.add(db)
            s.commit()
