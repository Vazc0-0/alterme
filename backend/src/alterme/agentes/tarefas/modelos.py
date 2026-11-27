"""Formatos usados pelo agente de Tarefas."""

from typing import Literal

from pydantic import BaseModel, Field


class AcaoTarefa(BaseModel):
    tipo: Literal["criar", "concluir", "listar"] = Field(
        description="criar uma tarefa nova, concluir uma existente ou listar as pendentes"
    )
    titulo: str | None = Field(
        default=None, description="Para criar: título curto, começando com verbo"
    )
    categoria: Literal["diaria", "faculdade", "estudo", "trabalho", "pessoal"] = Field(
        default="pessoal", description="Para criar: categoria da tarefa"
    )
    prazo: str | None = Field(
        default=None, description="Para criar: data limite YYYY-MM-DD, se houver"
    )
    prioridade: Literal["baixa", "media", "alta"] = Field(
        default="media", description="Para criar: alta se for urgente ou prova/entrega próxima"
    )
    tarefa_id: int | None = Field(
        default=None, description="Para concluir: id da tarefa pendente correspondente"
    )


class InterpretacaoTarefas(BaseModel):
    acoes: list[AcaoTarefa] = Field(default_factory=list)
    mensagem: str = Field(description="Resposta curta em português para o usuário")
