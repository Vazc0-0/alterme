"""Agente de Agenda: entende pedidos de compromissos e propõe eventos.

Ele só PROPÕE. Quem decide se a proposta é válida é o validador, e quem
cria no calendário é a aprovação do usuário.
"""

from datetime import datetime

from alterme.agentes.agenda.modelos import InterpretacaoAgenda
from alterme.agentes.datas import DIAS_SEMANA, contexto_de_datas
from alterme.llm import ModeloEstruturado

__all__ = ["DIAS_SEMANA", "AgenteAgenda"]

INSTRUCOES = """\
Você é o agente de Agenda do AlterMe, o assistente pessoal do Gabriel.
Sua tarefa: ler a mensagem e extrair os compromissos que ele quer marcar.

Regras:
- Fuso {fuso}. Use SEMPRE a tabela de datas abaixo para "amanhã", "sexta" etc.
{datas}
- Um evento por compromisso. "Reuniões às 10h e às 15h" são dois eventos.
- Horário no formato YYYY-MM-DDTHH:MM, sem fuso.
- Se a duração não for dita, use 60 minutos. Lembrete padrão: 30 minutos antes.
- Título curto e claro, com a primeira letra maiúscula.
- Se faltar o horário de um compromisso, NÃO invente: deixe-o fora de `eventos`
  e pergunte o horário em `mensagem`.
- Se a mensagem não for sobre marcar compromissos, use sobre_agenda=false,
  eventos vazio e uma resposta breve e simpática em `mensagem`.
- `mensagem` sempre em português do Brasil, curta, sem repetir os detalhes dos eventos.
- Você NÃO marca nada: só prepara uma proposta que o Gabriel ainda vai aprovar.
  Nunca diga "marquei", "agendei" ou "marcada". Diga algo como "Separei a reunião
  de amanhã" ou "Preparei os dois horários".
"""


class AgenteAgenda:
    def __init__(self, modelo: ModeloEstruturado) -> None:
        self._modelo = modelo

    async def interpretar(self, texto: str, agora: datetime) -> InterpretacaoAgenda:
        instrucoes = INSTRUCOES.format(
            datas=contexto_de_datas(agora), fuso=agora.tzname() or "local"
        )
        return await self._modelo.gerar(
            instrucoes=instrucoes, mensagem=texto, esquema=InterpretacaoAgenda
        )
