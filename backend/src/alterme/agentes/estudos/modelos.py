"""Formatos usados pelo agente de Estudos."""

from typing import Literal

from pydantic import BaseModel, Field


class AcaoEstudo(BaseModel):
    tipo: Literal["criar_meta", "registrar_sessao", "planejar", "progresso"] = Field(
        description=(
            "criar_meta: objetivo contínuo (certificação, curso, projeto) com horas por semana; "
            "registrar_sessao: ele conta que estudou; planejar: montar horários de estudo; "
            "progresso: quanto já estudou"
        )
    )
    titulo: str | None = Field(
        default=None, description="Para criar_meta: nome curto (ex.: 'AZ-900')"
    )
    horas_semana: float | None = Field(
        default=None, description="Para criar_meta: horas por semana"
    )
    prazo: str | None = Field(default=None, description="Para criar_meta: data alvo YYYY-MM-DD")
    meta_id: int | None = Field(default=None, description="Para registrar_sessao: id da meta")
    minutos: int | None = Field(
        default=None, description="Para registrar_sessao: minutos estudados"
    )
    dias: int | None = Field(
        default=None, description="Para planejar: quantos dias à frente (padrão 7)"
    )


class InterpretacaoEstudos(BaseModel):
    acoes: list[AcaoEstudo] = Field(default_factory=list)
    mensagem: str = Field(description="Resposta curta em português para o usuário")
