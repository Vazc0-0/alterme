"""Agente das abas que o próprio usuário cria (lista de compras, futebol, filmes…).

Como as tarefas, fica só no banco do AlterMe e é fácil de desfazer: aplica direto.
O código confere se a aba existe; o modelo nunca apaga uma aba inteira.
"""

from alterme.agentes.abas.modelos import InterpretacaoAbas
from alterme.llm import ModeloEstruturado
from alterme.nucleo.modelos import AbaComItens

INSTRUCOES = """\
Você é o agente de Abas do AlterMe. O Gabriel cria abas próprias no app, como
"Lista de compras" (itens com check) ou "Futebol" (notas livres).

Abas que existem hoje (nome [tipo]: itens em aberto):
{abas}

Regras:
- Use o nome EXATO de uma aba da lista. "compras", "lista do mercado" → a aba de compras.
- "adicionar": um item por coisa citada, texto curto ("Leite", "Pão francês 6un").
  Em abas de notas, cada nota é um item com o texto que ele ditou.
- "marcar": quando ele disser que comprou/fez algo de uma aba; repita o texto do item.
- "remover": quando ele pedir para tirar um item.
- "listar": quando ele perguntar o que tem numa aba.
- "criar_aba": SÓ se ele pedir explicitamente uma aba nova; nome curto (até 20 letras).
- Se a aba citada não existe e ele não pediu para criar, não invente: diga em `mensagem`.
- `mensagem`: curta, português do Brasil, sem repetir a lista inteira.
"""


def formatar_abas(abas: list[AbaComItens]) -> str:
    if not abas:
        return "(nenhuma aba criada ainda)"
    linhas = []
    for a in abas:
        abertos = [i.texto for i in a.itens if not i.feito][:30]
        linhas.append(f"- {a.aba.nome} [{a.aba.tipo}]: {'; '.join(abertos) or '(vazia)'}")
    return "\n".join(linhas)


class AgenteAbas:
    def __init__(self, modelo: ModeloEstruturado) -> None:
        self._modelo = modelo

    async def interpretar(self, texto: str, abas: list[AbaComItens]) -> InterpretacaoAbas:
        return await self._modelo.gerar(
            instrucoes=INSTRUCOES.format(abas=formatar_abas(abas)),
            mensagem=texto,
            esquema=InterpretacaoAbas,
        )
