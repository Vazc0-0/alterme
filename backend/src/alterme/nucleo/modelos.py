"""Contratos entre a API e o núcleo.

A API converte o que chega do app para `MensagemEntrada` e devolve `RespostaSaida`.
O núcleo não depende de HTTP nem do app: dá para testar e evoluir isolado.
"""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

Categoria = Literal["diaria", "faculdade", "estudo", "trabalho", "pessoal"]
Prioridade = Literal["baixa", "media", "alta"]


class MensagemEntrada(BaseModel):
    canal: str = Field(description="Origem da mensagem, ex.: 'app'")
    usuario_id: str
    texto: str
    recebida_em: datetime


class EventoProposto(BaseModel):
    titulo: str
    inicio: datetime
    fim: datetime
    lembrete_minutos: int = 30
    local: str | None = None
    recorrencia: str | None = Field(
        default=None, description="Regra RRULE para eventos que se repetem (ex.: aulas)"
    )
    repete_ate: date | None = Field(default=None, description="Última data da repetição")
    avisos: list[str] = Field(
        default_factory=list, description="Alertas que não impedem a aprovação"
    )


class Proposta(BaseModel):
    id: str
    tipo: Literal["criar_eventos"] = "criar_eventos"
    eventos: list[EventoProposto]
    status: Literal["pendente", "aprovada", "recusada"] = "pendente"


class Tarefa(BaseModel):
    id: int
    titulo: str
    categoria: str
    prazo: date | None = None
    prioridade: str = "media"
    status: Literal["pendente", "concluida"] = "pendente"


class TarefaAfetada(BaseModel):
    acao: Literal["criada", "concluida"]
    tarefa: Tarefa


class Aula(BaseModel):
    id: int
    disciplina: str
    dia_semana: int
    inicio: str
    fim: str
    local: str | None = None


class Avaliacao(BaseModel):
    id: int
    disciplina: str
    tipo: str
    data: date
    hora: str | None = None
    descricao: str | None = None
    status: str = "pendente"
    tarefa_id: int | None = None
    missao_concluida: bool | None = Field(
        default=None, description="Se a tarefa de preparação ligada a esta avaliação já foi feita"
    )


class MetaEstudo(BaseModel):
    id: int
    titulo: str
    horas_semana: float
    prazo: date | None = None
    status: str = "ativa"


class ProgressoMeta(BaseModel):
    meta: MetaEstudo
    minutos_semana: int
    minutos_alvo: int


class RespostaSaida(BaseModel):
    texto: str
    proposta: Proposta | None = Field(default=None, description="A primeira proposta (compat.)")
    propostas: list[Proposta] = Field(default_factory=list)
    tarefas: list[TarefaAfetada] = Field(default_factory=list)
    transcricao: str | None = Field(
        default=None, description="Quando a mensagem veio por áudio: o que foi entendido"
    )
    abas_alteradas: list[int] = Field(
        default_factory=list, description="Abas do usuário que o chat mudou"
    )


CorNeon = Literal["roxo", "ciano", "magenta", "lima", "ambar", "grafite"]


class Avatar(BaseModel):
    """O "outro eu": personagem montado no app a partir de opções fixas."""

    nome: str = Field(default="ALTER", min_length=1, max_length=16)
    capuz: CorNeon = "magenta"
    rosto: Literal["visor", "olhos"] = "visor"
    cor_visor: Literal["ciano", "magenta", "lima", "ambar"] = "ciano"
    pele: Literal["p1", "p2", "p3", "p4", "p5"] = "p2"
    roupa: CorNeon = "roxo"
    acessorio: Literal["nenhum", "antena", "fone", "coroa"] = "antena"


IconeAba = Literal[
    "estrela",
    "carrinho",
    "bola",
    "livro",
    "coracao",
    "nota",
    "haltere",
    "musica",
    "controle",
    "dinheiro",
    "casa",
    "aviao",
]
TipoAba = Literal["lista", "notas"]

LIMITE_ABAS = 12
LIMITE_ITENS = 300


class NovaAba(BaseModel):
    nome: str = Field(min_length=1, max_length=20)
    tipo: TipoAba = "lista"
    icone: IconeAba = "estrela"
    cor: CorNeon = "ciano"


class EdicaoAba(BaseModel):
    nome: str | None = Field(default=None, min_length=1, max_length=20)
    icone: IconeAba | None = None
    cor: CorNeon | None = None


class Aba(BaseModel):
    id: int
    nome: str
    tipo: TipoAba
    icone: IconeAba
    cor: CorNeon
    abertos: int = Field(default=0, description="Itens ainda não marcados")


class ItemAba(BaseModel):
    id: int
    texto: str
    feito: bool = False


class AbaComItens(BaseModel):
    aba: Aba
    itens: list[ItemAba]


class NovoItem(BaseModel):
    texto: str = Field(min_length=1, max_length=500)


class EdicaoItem(BaseModel):
    texto: str | None = Field(default=None, min_length=1, max_length=500)
    feito: bool | None = None


class Jogador(BaseModel):
    """Nível e XP calculados pelo código, a partir do que foi feito de verdade."""

    nivel: int
    xp_total: int
    xp_no_nivel: int
    xp_proximo: int
    sequencia_dias: int
    estudou_hoje: bool
    minutos_estudados: int
    tarefas_concluidas: int


class Perfil(BaseModel):
    avatar: Avatar
    jogador: Jogador


class BlocoSugerido(BaseModel):
    titulo: str
    inicio: datetime
    fim: datetime


class PainelEstudos(BaseModel):
    progresso: list[ProgressoMeta]
    jogador: Jogador
    sugestoes: list[BlocoSugerido] = Field(default_factory=list)
    aviso: str | None = None


class EventoDoDia(BaseModel):
    titulo: str
    inicio: datetime
    fim: datetime


class Hoje(BaseModel):
    data: date
    eventos: list[EventoDoDia]
    tarefas: list[Tarefa]
    aulas: list[Aula] = Field(default_factory=list)
    avaliacoes: list[Avaliacao] = Field(default_factory=list)
    estudos: list[ProgressoMeta] = Field(default_factory=list)
    resumo: str = ""
    aviso: str | None = None
    jogador: Jogador | None = None


class Faculdade(BaseModel):
    aulas: list[Aula]
    avaliacoes: list[Avaliacao]
