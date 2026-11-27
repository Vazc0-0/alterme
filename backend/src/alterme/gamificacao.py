"""Nível, XP e sequência do personagem — regras fixas, sem IA.

O XP vem só do que foi feito de verdade: 1 XP por minuto estudado e
20 XP por tarefa concluída. Cada nível pede 50 XP a mais que o anterior
(nível 1 → 2 pede 100, 2 → 3 pede 150, …).
"""

from datetime import date, timedelta

from alterme.nucleo.modelos import Jogador

XP_POR_MINUTO = 1
XP_POR_TAREFA = 20
XP_PRIMEIRO_NIVEL = 100
XP_A_MAIS_POR_NIVEL = 50


def xp_para_subir(nivel: int) -> int:
    return XP_PRIMEIRO_NIVEL + XP_A_MAIS_POR_NIVEL * (nivel - 1)


def nivel_do_xp(xp: int) -> tuple[int, int, int]:
    """Devolve (nível, XP dentro do nível, XP que o nível pede)."""
    nivel, resto = 1, max(0, xp)
    while resto >= xp_para_subir(nivel):
        resto -= xp_para_subir(nivel)
        nivel += 1
    return nivel, resto, xp_para_subir(nivel)


def sequencia(dias: set[date], hoje: date) -> int:
    """Dias seguidos com estudo. Se ainda não estudou hoje, conta até ontem."""
    dia = hoje if hoje in dias else hoje - timedelta(days=1)
    total = 0
    while dia in dias:
        total += 1
        dia -= timedelta(days=1)
    return total


def calcular_jogador(
    *, minutos: int, tarefas_concluidas: int, dias_com_estudo: set[date], hoje: date
) -> Jogador:
    xp = minutos * XP_POR_MINUTO + tarefas_concluidas * XP_POR_TAREFA
    nivel, no_nivel, proximo = nivel_do_xp(xp)
    return Jogador(
        nivel=nivel,
        xp_total=xp,
        xp_no_nivel=no_nivel,
        xp_proximo=proximo,
        sequencia_dias=sequencia(dias_com_estudo, hoje),
        estudou_hoje=hoje in dias_com_estudo,
        minutos_estudados=minutos,
        tarefas_concluidas=tarefas_concluidas,
    )
