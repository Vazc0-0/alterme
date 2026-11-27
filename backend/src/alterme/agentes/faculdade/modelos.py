"""Formatos usados pelo agente de Faculdade."""

from typing import Literal

from pydantic import BaseModel, Field

DiaSemana = Literal["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
TipoAvaliacao = Literal["prova", "trabalho", "entrega", "seminario", "outro"]


class AcaoFaculdade(BaseModel):
    tipo: Literal["cadastrar_aula", "registrar_avaliacao", "listar"] = Field(
        description="cadastrar uma aula fixa da grade, registrar prova/trabalho, ou listar"
    )
    disciplina: str | None = Field(
        default=None, description="Nome da disciplina como o Gabriel chama (ex.: 'GA', 'ED')"
    )
    dia_semana: DiaSemana | None = Field(default=None, description="Para aula: dia da semana")
    inicio: str | None = Field(default=None, description="Para aula: horário de início HH:MM")
    fim: str | None = Field(default=None, description="Para aula: horário de término HH:MM")
    local: str | None = Field(default=None, description="Sala/bloco, se dito")
    avaliacao: TipoAvaliacao | None = Field(default=None, description="Para avaliação: o tipo")
    data: str | None = Field(default=None, description="Para avaliação: data YYYY-MM-DD")
    hora: str | None = Field(default=None, description="Para avaliação: horário HH:MM, se dito")
    descricao: str | None = Field(default=None, description="Detalhe curto (conteúdo, tema)")


class InterpretacaoFaculdade(BaseModel):
    acoes: list[AcaoFaculdade] = Field(default_factory=list)
    mensagem: str = Field(description="Resposta curta em português para o usuário")
