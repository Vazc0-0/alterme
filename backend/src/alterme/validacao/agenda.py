"""Regras determinísticas da agenda. O LLM propõe; este código decide.

- Erros impedem a proposta (evento no passado, horário inválido, duração absurda).
- Avisos aparecem no card, mas o usuário pode aprovar mesmo assim (ex.: conflito).
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from alterme.agentes.agenda.modelos import EventoExtraido
from alterme.ferramentas.calendario import EventoExistente
from alterme.nucleo.modelos import EventoProposto

DURACAO_MAXIMA = timedelta(hours=12)
TOLERANCIA_PASSADO = timedelta(minutes=5)
INICIO_MADRUGADA, FIM_MADRUGADA = 0, 6


@dataclass
class ResultadoValidacao:
    eventos: list[EventoProposto] = field(default_factory=list)
    erros: list[str] = field(default_factory=list)


def converter(extraido: EventoExtraido, fuso) -> EventoProposto:
    """Converte o horário local devolvido pelo LLM em datetime com fuso."""
    inicio = datetime.fromisoformat(extraido.inicio).replace(tzinfo=fuso)
    fim = inicio + timedelta(minutes=extraido.duracao_minutos)
    return EventoProposto(
        titulo=extraido.titulo.strip(),
        inicio=inicio,
        fim=fim,
        lembrete_minutos=max(0, min(extraido.lembrete_minutos, 24 * 60)),
        local=extraido.local,
    )


def _sobrepoe(a_inicio: datetime, a_fim: datetime, b_inicio: datetime, b_fim: datetime) -> bool:
    return a_inicio < b_fim and b_inicio < a_fim


def validar_eventos(
    extraidos: list[EventoExtraido],
    *,
    agora: datetime,
    existentes: list[EventoExistente],
    fuso,
) -> ResultadoValidacao:
    resultado = ResultadoValidacao()

    for extraido in extraidos:
        nome = extraido.titulo or "evento"
        try:
            evento = converter(extraido, fuso)
        except ValueError:
            resultado.erros.append(f"Não entendi o horário de “{nome}”.")
            continue

        if not evento.titulo:
            resultado.erros.append("Um dos eventos ficou sem título.")
            continue
        if extraido.duracao_minutos <= 0:
            resultado.erros.append(f"“{nome}” ficou com duração inválida.")
            continue
        if evento.fim - evento.inicio > DURACAO_MAXIMA:
            resultado.erros.append(f"“{nome}” passaria de 12 horas. Confirma a duração?")
            continue
        if evento.inicio < agora - TOLERANCIA_PASSADO:
            resultado.erros.append(f"“{nome}” ficaria no passado ({evento.inicio:%d/%m %H:%M}).")
            continue

        for outro in existentes:
            if _sobrepoe(evento.inicio, evento.fim, outro.inicio, outro.fim):
                evento.avisos.append(
                    f"Conflita com “{outro.titulo}” ({outro.inicio:%H:%M}–{outro.fim:%H:%M})."
                )
        for outro in resultado.eventos:
            if _sobrepoe(evento.inicio, evento.fim, outro.inicio, outro.fim):
                evento.avisos.append(f"Conflita com “{outro.titulo}”, desta mesma proposta.")
        if INICIO_MADRUGADA <= evento.inicio.hour < FIM_MADRUGADA:
            evento.avisos.append("Horário de madrugada. Era isso mesmo?")

        resultado.eventos.append(evento)

    return resultado
