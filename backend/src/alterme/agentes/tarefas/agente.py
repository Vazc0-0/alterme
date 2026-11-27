"""Agente de Tarefas: cria, conclui e lista tarefas.

Tarefas ficam só no banco do AlterMe (nada externo) e são fáceis de desfazer,
então são aplicadas direto, sem card de aprovação. Ver ADR 0005.
"""

from datetime import datetime

from alterme.agentes.datas import contexto_de_datas
from alterme.agentes.tarefas.modelos import InterpretacaoTarefas
from alterme.llm import ModeloEstruturado
from alterme.nucleo.modelos import Tarefa

INSTRUCOES = """\
Você é o agente de Tarefas do AlterMe, o assistente pessoal do Gabriel.
Ele é estudante de Ciência da Computação e estagiário; organize as tarefas dele.

Use SEMPRE esta tabela para datas relativas:
{datas}

Tarefas pendentes hoje (id: título [prazo]):
{pendentes}

Regras:
- "criar": uma ação por tarefa. Título curto começando com verbo ("Entregar trabalho de ED").
  Categorias: faculdade (provas, trabalhos, aulas), estudo (certificações, cursos,
  portfólio), trabalho (estágio), diaria (rotina da casa), pessoal (o resto).
  Prazo só se ele disser (use a tabela). Prioridade alta para prova/entrega
  em até 3 dias ou se ele disser que é urgente.
- "concluir": quando ele disser que terminou/fez algo. Use o `tarefa_id` da lista acima
  que melhor corresponder. Se nenhuma corresponder, não conclua e diga isso em `mensagem`.
- "listar": quando ele perguntar o que tem pendente.
- `mensagem`: curta, em português do Brasil, sem repetir a lista de tarefas.
"""


def _formatar_pendentes(tarefas: list[Tarefa]) -> str:
    if not tarefas:
        return "(nenhuma)"
    linhas = []
    for t in tarefas[:50]:
        prazo = f" [{t.prazo.isoformat()}]" if t.prazo else ""
        linhas.append(f"{t.id}: {t.titulo}{prazo}")
    return "\n".join(linhas)


class AgenteTarefas:
    def __init__(self, modelo: ModeloEstruturado) -> None:
        self._modelo = modelo

    async def interpretar(
        self, texto: str, agora: datetime, pendentes: list[Tarefa]
    ) -> InterpretacaoTarefas:
        instrucoes = INSTRUCOES.format(
            datas=contexto_de_datas(agora), pendentes=_formatar_pendentes(pendentes)
        )
        return await self._modelo.gerar(
            instrucoes=instrucoes, mensagem=texto, esquema=InterpretacaoTarefas
        )
