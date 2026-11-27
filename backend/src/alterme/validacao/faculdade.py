"""Regras determinísticas da faculdade: horários, datas e repetição das aulas."""

import re
from datetime import UTC, date, datetime, time, timedelta

from alterme.nucleo.modelos import EventoProposto

DIAS = {
    "segunda": 0,
    "terça": 1,
    "terca": 1,
    "quarta": 2,
    "quinta": 3,
    "sexta": 4,
    "sábado": 5,
    "sabado": 5,
    "domingo": 6,
}
DURACAO_AVALIACAO = {"prova": 120, "seminario": 60}
_HORA = re.compile(r"^(\d{1,2})[:h]?(\d{2})?$")


def ler_hora(valor: str | None) -> time | None:
    """Aceita '19:00', '19h', '19h30', '7:5' não. Devolve None se não der para ler."""
    if not valor:
        return None
    m = _HORA.match(valor.strip().lower().replace(" ", ""))
    if not m:
        return None
    hora, minuto = int(m.group(1)), int(m.group(2) or 0)
    if hora > 23 or minuto > 59:
        return None
    return time(hora, minuto)


def proxima_data(dia_semana: int, hoje: date) -> date:
    """Próxima ocorrência do dia da semana, contando hoje."""
    return hoje + timedelta(days=(dia_semana - hoje.weekday()) % 7)


def fim_do_semestre(hoje: date, configurado: date | None = None) -> date:
    """Até quando as aulas se repetem. Padrão: 20/12 no 2º semestre, 30/06 no 1º."""
    if configurado and configurado >= hoje:
        return configurado
    return date(hoje.year, 6, 30) if hoje.month <= 6 else date(hoje.year, 12, 20)


def evento_de_aula(
    *,
    disciplina: str,
    dia_semana: int,
    inicio: time,
    fim: time,
    local: str | None,
    hoje: date,
    ate: date,
    fuso,
) -> EventoProposto:
    primeira = proxima_data(dia_semana, hoje)
    comeco = datetime.combine(primeira, inicio, tzinfo=fuso)
    termino = datetime.combine(primeira, fim, tzinfo=fuso)
    # UNTIL em UTC, no fim do último dia
    limite = datetime.combine(ate, time(23, 59, 59), tzinfo=fuso)
    until = limite.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    return EventoProposto(
        titulo=f"Aula de {disciplina}",
        inicio=comeco,
        fim=termino,
        lembrete_minutos=15,
        local=local,
        recorrencia=f"FREQ=WEEKLY;UNTIL={until}",
        repete_ate=ate,
    )


def evento_de_avaliacao(
    *, disciplina: str, tipo: str, data: date, hora: time, local: str | None, fuso
) -> EventoProposto:
    inicio = datetime.combine(data, hora, tzinfo=fuso)
    nome = {
        "prova": "Prova",
        "trabalho": "Trabalho",
        "entrega": "Entrega",
        "seminario": "Seminário",
    }.get(tipo, "Avaliação")
    return EventoProposto(
        titulo=f"{nome} de {disciplina}",
        inicio=inicio,
        fim=inicio + timedelta(minutes=DURACAO_AVALIACAO.get(tipo, 60)),
        lembrete_minutos=60,
        local=local,
    )


def titulo_da_tarefa(tipo: str, disciplina: str) -> str:
    if tipo == "prova":
        return f"Estudar para a prova de {disciplina}"
    if tipo == "seminario":
        return f"Preparar seminário de {disciplina}"
    return f"Entregar trabalho de {disciplina}"
