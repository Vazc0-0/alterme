"""Planejador de estudos: encaixa blocos nos horários livres. Sem IA, só regras.

Entrada: metas (com horas/semana e o que já foi feito), compromissos ocupados e as
janelas em que dá para estudar. Saída: blocos propostos, distribuídos entre as metas.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from alterme.nucleo.modelos import EventoProposto, ProgressoMeta

# 0 = segunda … 6 = domingo. Padrão pensado para quem estagia de dia e estuda à noite.
JANELAS_PADRAO = "0-4=06:30-08:00,19:00-23:00;5-6=09:00-12:00,14:00-18:00"


@dataclass(frozen=True)
class Intervalo:
    inicio: datetime
    fim: datetime


def ler_janelas(texto: str) -> dict[int, list[tuple[time, time]]]:
    """'0-4=19:00-23:00;5-6=09:00-12:00,14:00-18:00' → {0: [(19:00, 23:00)], …}"""
    janelas: dict[int, list[tuple[time, time]]] = {d: [] for d in range(7)}
    for grupo in filter(None, (g.strip() for g in texto.split(";"))):
        dias, _, faixas = grupo.partition("=")
        primeiro, _, ultimo = dias.partition("-")
        for dia in range(int(primeiro), int(ultimo or primeiro) + 1):
            for faixa in filter(None, (f.strip() for f in faixas.split(","))):
                ini, _, fim = faixa.partition("-")
                janelas[dia].append((time.fromisoformat(ini), time.fromisoformat(fim)))
    return janelas


def _arredondar_para_cima(momento: datetime) -> datetime:
    """Próximo :00 ou :30 (se já estiver em um deles, fica)."""
    momento = momento.replace(second=0, microsecond=0)
    resto = momento.minute % 30
    return momento if resto == 0 else momento + timedelta(minutes=30 - resto)


def _livres(janela: Intervalo, ocupados: list[Intervalo]) -> list[Intervalo]:
    livres = [janela]
    for oc in ocupados:
        novos = []
        for livre in livres:
            if oc.fim <= livre.inicio or oc.inicio >= livre.fim:
                novos.append(livre)
                continue
            if oc.inicio > livre.inicio:
                novos.append(Intervalo(livre.inicio, oc.inicio))
            if oc.fim < livre.fim:
                novos.append(Intervalo(oc.fim, livre.fim))
        livres = novos
    return livres


def planejar_blocos(
    *,
    progresso: list[ProgressoMeta],
    ocupados: list[Intervalo],
    agora: datetime,
    dias: int = 7,
    janelas: dict[int, list[tuple[time, time]]],
    bloco_minutos: int = 60,
    max_blocos_por_dia: int = 2,
    folga_minutos: int = 15,
) -> list[EventoProposto]:
    fuso = agora.tzinfo
    faltando = {p.meta.id: max(0, p.minutos_alvo - p.minutos_semana) for p in progresso}
    metas = [p.meta for p in progresso if faltando[p.meta.id] > 0]
    if not metas:
        return []

    bloco = timedelta(minutes=bloco_minutos)
    folga = timedelta(minutes=folga_minutos)
    # Não marca em cima da hora nem cola em outro compromisso
    ocupados = [Intervalo(o.inicio - folga, o.fim + folga) for o in ocupados]
    blocos: list[EventoProposto] = []
    vez = 0

    for d in range(dias):
        dia: date = agora.date() + timedelta(days=d)
        no_dia = 0
        for ini, fim in janelas.get(dia.weekday(), []):
            janela = Intervalo(
                datetime.combine(dia, ini, tzinfo=fuso), datetime.combine(dia, fim, tzinfo=fuso)
            )
            for livre in _livres(janela, ocupados):
                inicio = _arredondar_para_cima(max(livre.inicio, agora + timedelta(minutes=30)))
                while inicio + bloco <= livre.fim and no_dia < max_blocos_por_dia:
                    pendentes = [m for m in metas if faltando[m.id] > 0]
                    if not pendentes:
                        return blocos
                    meta = pendentes[vez % len(pendentes)]
                    vez += 1
                    blocos.append(
                        EventoProposto(
                            titulo=f"📚 Estudar {meta.titulo}",
                            inicio=inicio,
                            fim=inicio + bloco,
                            lembrete_minutos=10,
                        )
                    )
                    faltando[meta.id] -= bloco_minutos
                    no_dia += 1
                    inicio = _arredondar_para_cima(inicio + bloco + folga)
    return blocos
