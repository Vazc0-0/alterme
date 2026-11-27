"""Acesso ao banco. O resto do sistema só fala com estes repositórios."""

import json
import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import Engine
from sqlmodel import Session, col, func, select

from alterme.memoria.tabelas import (
    AulaDB,
    AvaliacaoDB,
    MetaEstudoDB,
    PerfilDB,
    PropostaDB,
    SessaoEstudoDB,
    TarefaDB,
)
from alterme.nucleo.modelos import (
    Aula,
    Avaliacao,
    Avatar,
    EventoProposto,
    MetaEstudo,
    ProgressoMeta,
    Proposta,
    Tarefa,
)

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

    def total_concluidas(self) -> int:
        with Session(self._engine) as s:
            consulta = (
                select(func.count()).select_from(TarefaDB).where(TarefaDB.status == "concluida")
            )
            return int(s.exec(consulta).one())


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


class RepositorioFaculdade:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    # Aulas
    def criar_aula(
        self, *, disciplina: str, dia_semana: int, inicio: str, fim: str, local: str | None
    ) -> Aula:
        with Session(self._engine) as s:
            db = AulaDB(
                disciplina=disciplina, dia_semana=dia_semana, inicio=inicio, fim=fim, local=local
            )
            s.add(db)
            s.commit()
            s.refresh(db)
            return Aula.model_validate(db, from_attributes=True)

    def aula_existe(self, *, disciplina: str, dia_semana: int, inicio: str) -> bool:
        with Session(self._engine) as s:
            consulta = select(AulaDB).where(
                col(AulaDB.disciplina).ilike(disciplina),
                AulaDB.dia_semana == dia_semana,
                AulaDB.inicio == inicio,
            )
            return s.exec(consulta).first() is not None

    def aulas(self, dia_semana: int | None = None) -> list[Aula]:
        with Session(self._engine) as s:
            consulta = select(AulaDB)
            if dia_semana is not None:
                consulta = consulta.where(AulaDB.dia_semana == dia_semana)
            consulta = consulta.order_by(col(AulaDB.dia_semana), col(AulaDB.inicio))
            return [Aula.model_validate(a, from_attributes=True) for a in s.exec(consulta)]

    # Avaliações
    def criar_avaliacao(
        self,
        *,
        disciplina: str,
        tipo: str,
        data: date,
        hora: str | None,
        descricao: str | None,
        tarefa_id: int | None,
    ) -> Avaliacao:
        with Session(self._engine) as s:
            db = AvaliacaoDB(
                disciplina=disciplina,
                tipo=tipo,
                data=data,
                hora=hora,
                descricao=descricao,
                tarefa_id=tarefa_id,
            )
            s.add(db)
            s.commit()
            s.refresh(db)
            return Avaliacao.model_validate(db, from_attributes=True)

    def proximas_avaliacoes(self, a_partir_de: date, dias: int = 30) -> list[Avaliacao]:
        with Session(self._engine) as s:
            consulta = (
                select(AvaliacaoDB)
                .where(
                    AvaliacaoDB.status == "pendente",
                    AvaliacaoDB.data >= a_partir_de,
                    AvaliacaoDB.data <= a_partir_de + timedelta(days=dias),
                )
                .order_by(col(AvaliacaoDB.data), col(AvaliacaoDB.hora))
            )
            return [Avaliacao.model_validate(a, from_attributes=True) for a in s.exec(consulta)]


def _meta(db: MetaEstudoDB) -> MetaEstudo:
    return MetaEstudo.model_validate(db, from_attributes=True)


class RepositorioEstudos:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def criar_meta(self, *, titulo: str, horas_semana: float, prazo: date | None) -> MetaEstudo:
        with Session(self._engine) as s:
            db = MetaEstudoDB(titulo=titulo, horas_semana=horas_semana, prazo=prazo)
            s.add(db)
            s.commit()
            s.refresh(db)
            return _meta(db)

    def atualizar_meta(self, meta_id: int, *, horas_semana: float | None, prazo: date | None):
        with Session(self._engine) as s:
            db = s.get(MetaEstudoDB, meta_id)
            if db is None:
                return None
            if horas_semana:
                db.horas_semana = horas_semana
            if prazo:
                db.prazo = prazo
            s.add(db)
            s.commit()
            s.refresh(db)
            return _meta(db)

    def metas_ativas(self) -> list[MetaEstudo]:
        with Session(self._engine) as s:
            consulta = (
                select(MetaEstudoDB)
                .where(MetaEstudoDB.status == "ativa")
                .order_by(
                    col(MetaEstudoDB.prazo).is_(None), col(MetaEstudoDB.prazo), col(MetaEstudoDB.id)
                )
            )
            return [_meta(m) for m in s.exec(consulta)]

    def registrar_sessao(self, *, meta_id: int, data: date, minutos: int) -> None:
        with Session(self._engine) as s:
            s.add(SessaoEstudoDB(meta_id=meta_id, data=data, minutos=minutos))
            s.commit()

    def minutos_totais(self) -> int:
        with Session(self._engine) as s:
            return int(s.exec(select(func.sum(SessaoEstudoDB.minutos))).one() or 0)

    def dias_com_estudo(self, desde: date) -> set[date]:
        with Session(self._engine) as s:
            consulta = select(SessaoEstudoDB.data).where(SessaoEstudoDB.data >= desde).distinct()
            return set(s.exec(consulta))

    def progresso_da_semana(self, hoje: date) -> list[ProgressoMeta]:
        """Minutos estudados de segunda até hoje, por meta ativa."""
        segunda = hoje - timedelta(days=hoje.weekday())
        metas = self.metas_ativas()
        with Session(self._engine) as s:
            consulta = (
                select(SessaoEstudoDB.meta_id, func.sum(SessaoEstudoDB.minutos))
                .where(SessaoEstudoDB.data >= segunda, SessaoEstudoDB.data <= hoje)
                .group_by(SessaoEstudoDB.meta_id)
            )
            feitos = {meta_id: int(total or 0) for meta_id, total in s.exec(consulta)}
        return [
            ProgressoMeta(
                meta=m, minutos_semana=feitos.get(m.id, 0), minutos_alvo=round(m.horas_semana * 60)
            )
            for m in metas
        ]


class RepositorioPerfil:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def avatar(self) -> Avatar:
        with Session(self._engine) as s:
            db = s.get(PerfilDB, 1)
            return Avatar.model_validate_json(db.avatar) if db else Avatar()

    def salvar_avatar(self, avatar: Avatar) -> Avatar:
        with Session(self._engine) as s:
            db = s.get(PerfilDB, 1) or PerfilDB(id=1, avatar="")
            db.avatar = avatar.model_dump_json()
            db.atualizado_em = datetime.now(UTC)
            s.add(db)
            s.commit()
        return avatar
