"""Formatos usados pelo agente de Agenda."""

from pydantic import BaseModel, Field


class EventoExtraido(BaseModel):
    """O que o LLM consegue tirar da mensagem. Horário local, sem fuso."""

    titulo: str = Field(description="Título curto do evento, ex.: 'Reunião com o time'")
    inicio: str = Field(description="Data e hora de início no formato YYYY-MM-DDTHH:MM (local)")
    duracao_minutos: int = Field(default=60, description="Duração em minutos; 60 se não informada")
    lembrete_minutos: int = Field(default=30, description="Minutos antes para lembrar; 30 padrão")
    local: str | None = Field(default=None, description="Local, se mencionado")


class InterpretacaoAgenda(BaseModel):
    sobre_agenda: bool = Field(
        description="true se a mensagem pede para marcar compromissos/reuniões/eventos"
    )
    eventos: list[EventoExtraido] = Field(
        default_factory=list, description="Eventos a criar; vazio se faltar informação"
    )
    mensagem: str = Field(
        description=(
            "Resposta curta em português para o usuário. Se faltar o horário de algum "
            "evento, pergunte. Se não for sobre agenda, responda de forma breve."
        )
    )
