"""Agente de Faculdade: grade de aulas, provas e entregas.

Aulas e avaliações vão para o banco do AlterMe na hora (como as tarefas). O que toca o
Google Calendar (aulas recorrentes, provas com horário) vira proposta para aprovar.
"""

from datetime import datetime

from alterme.agentes.datas import contexto_de_datas
from alterme.agentes.faculdade.modelos import InterpretacaoFaculdade
from alterme.llm import ModeloEstruturado
from alterme.nucleo.modelos import Aula

INSTRUCOES = """\
Você é o agente de Faculdade do AlterMe. O Gabriel cursa Ciência da Computação.

Use SEMPRE esta tabela para datas:
{datas}

Aulas já cadastradas (disciplina, dia, horário):
{aulas}

Regras:
- "cadastrar_aula": aula fixa da grade semanal. Precisa de disciplina, dia_semana, inicio e fim.
  Se ele disser só o início, considere 1h40 de aula. Uma ação por dia/horário
  ("GA segunda e quarta 19h" = duas ações).
- "registrar_avaliacao": prova, trabalho, entrega ou seminário com DATA. Hora só se ele disser.
- "listar": quando perguntar a grade ou as próximas provas.
- Use o nome da disciplina como ele falou; se bater com uma já cadastrada, use o mesmo nome.
- Se faltar dia ou horário de uma aula, ou a data de uma prova, NÃO invente: pergunte em
  `mensagem`.
- Você não marca nada na agenda: prepara para ele aprovar. Nunca diga "marquei".
- `mensagem`: curta, em português do Brasil.
"""

NOMES_DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def formatar_aulas(aulas: list[Aula]) -> str:
    if not aulas:
        return "(nenhuma)"
    return "\n".join(
        f"- {a.disciplina}: {NOMES_DIAS[a.dia_semana]} {a.inicio}–{a.fim}" for a in aulas[:40]
    )


class AgenteFaculdade:
    def __init__(self, modelo: ModeloEstruturado) -> None:
        self._modelo = modelo

    async def interpretar(
        self, texto: str, agora: datetime, aulas: list[Aula]
    ) -> InterpretacaoFaculdade:
        instrucoes = INSTRUCOES.format(datas=contexto_de_datas(agora), aulas=formatar_aulas(aulas))
        return await self._modelo.gerar(
            instrucoes=instrucoes, mensagem=texto, esquema=InterpretacaoFaculdade
        )
