"""Contexto de datas para os agentes.

Modelos de linguagem erram conta de calendário ("sexta" dita numa sexta). Em vez de
pedir que calculem, entregamos a tabela pronta dos próximos dias.
"""

from datetime import datetime, timedelta

DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


def contexto_de_datas(agora: datetime) -> str:
    hoje = agora.date()
    linhas = [
        f"Agora: {agora:%Y-%m-%d %H:%M} ({DIAS_SEMANA[hoje.weekday()]}).",
        f"hoje = {hoje.isoformat()}; amanhã = {(hoje + timedelta(days=1)).isoformat()};"
        f" depois de amanhã = {(hoje + timedelta(days=2)).isoformat()}",
        "Próximo dia da semana citado sozinho (nunca hoje):",
    ]
    for i in range(1, 8):
        dia = hoje + timedelta(days=i)
        linhas.append(f"- {DIAS_SEMANA[dia.weekday()]} = {dia.isoformat()}")
    linhas.append('"Semana que vem" + dia: some 7 dias à data da lista se o dia já estiver nela.')
    return "\n".join(linhas)
