from typing import Literal

from pydantic import BaseModel, Field


class AcaoAba(BaseModel):
    tipo: Literal["adicionar", "marcar", "remover", "listar", "criar_aba"] = Field(
        description=(
            "adicionar itens/notas a uma aba, marcar itens como feitos, remover itens, "
            "listar o que tem numa aba, ou criar_aba quando ele PEDIR uma aba nova"
        )
    )
    aba: str = Field(description="Nome da aba, como aparece na lista de abas (ou a nova)")
    itens: list[str] = Field(
        default_factory=list,
        description="Para adicionar: um texto por item. Para marcar/remover: os itens citados",
    )
    tipo_aba: Literal["lista", "notas"] = Field(
        default="lista", description="Só para criar_aba: lista (com check) ou notas (texto livre)"
    )


class InterpretacaoAbas(BaseModel):
    acoes: list[AcaoAba] = Field(default_factory=list)
    mensagem: str = Field(description="Resposta curta em português para o usuário")
