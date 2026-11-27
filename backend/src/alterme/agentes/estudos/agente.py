"""Agente de Estudos: metas de estudo, registro de sessões e planejamento da semana.

O agente só entende o pedido. Quem escolhe os horários é o planejador determinístico
(`validacao/estudos.py`), que respeita a agenda, as aulas e as janelas de estudo.
"""

from datetime import datetime

from alterme.agentes.datas import contexto_de_datas
from alterme.agentes.estudos.modelos import InterpretacaoEstudos
from alterme.llm import ModeloEstruturado
from alterme.nucleo.modelos import ProgressoMeta

INSTRUCOES = """\
Você é o agente de Estudos do AlterMe. O Gabriel estuda para certificações (Azure, GitHub,
IA), faz projetos de portfólio e cursa Ciência da Computação.

Use SEMPRE esta tabela para datas:
{datas}

Metas ativas (id: título — feito/alvo nesta semana):
{metas}

Regras:
- "criar_meta": objetivo contínuo ("quero estudar AZ-900 4h por semana até janeiro").
  Se ele não disser horas/semana, use 3. Se a meta já existe na lista, não crie de novo.
- "registrar_sessao": "estudei 1h de AZ-900" → meta_id da lista e minutos (1h = 60).
  Se não houver meta correspondente, crie a meta antes (criar_meta) e diga isso.
- "planejar": "monta meus horários de estudo", "planeja a semana". Você NÃO escolhe horários.
- "progresso": "quanto estudei essa semana?".
- Pode combinar ações (criar a meta e já planejar).
- Você não marca nada na agenda; o planejamento vira proposta para ele aprovar.
- `mensagem`: curta, em português do Brasil, sem inventar horários.
"""


def formatar_metas(progresso: list[ProgressoMeta]) -> str:
    if not progresso:
        return "(nenhuma)"
    return "\n".join(
        f"{p.meta.id}: {p.meta.titulo} — {p.minutos_semana // 60}h{p.minutos_semana % 60:02d}"
        f"/{p.minutos_alvo // 60}h{p.minutos_alvo % 60:02d}"
        for p in progresso
    )


class AgenteEstudos:
    def __init__(self, modelo: ModeloEstruturado) -> None:
        self._modelo = modelo

    async def interpretar(
        self, texto: str, agora: datetime, progresso: list[ProgressoMeta]
    ) -> InterpretacaoEstudos:
        instrucoes = INSTRUCOES.format(
            datas=contexto_de_datas(agora), metas=formatar_metas(progresso)
        )
        return await self._modelo.gerar(
            instrucoes=instrucoes, mensagem=texto, esquema=InterpretacaoEstudos
        )
