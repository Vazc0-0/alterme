"""Compara o que o AlterMe fez com o que o cenário espera. Sem IA, só regras."""

from dataclasses import dataclass, field


@dataclass
class Obtido:
    agentes: list[str] = field(default_factory=list)
    eventos: list[str] = field(default_factory=list)  # "YYYY-MM-DDTHH:MM"
    eventos_estudo: int = 0
    tarefas: list[tuple[str, str]] = field(default_factory=list)  # (título, prazo ou "")
    aulas: list[tuple[str, int, str]] = field(default_factory=list)
    avaliacoes: list[tuple[str, str, str]] = field(default_factory=list)  # (disc, tipo, data)
    metas: list[str] = field(default_factory=list)


@dataclass
class Checagem:
    nome: str
    ok: bool
    detalhe: str = ""


def _contem(texto: str, trecho: str) -> bool:
    return trecho.lower() in texto.lower()


def verificar(esperado: dict, obtido: Obtido) -> list[Checagem]:
    checagens: list[Checagem] = []

    if "agentes" in esperado:
        ok = sorted(esperado["agentes"]) == sorted(obtido.agentes)
        checagens.append(
            Checagem("roteamento", ok, f"esperado {esperado['agentes']}, veio {obtido.agentes}")
        )

    if "eventos" in esperado:
        ok = sorted(esperado["eventos"]) == sorted(obtido.eventos)
        checagens.append(
            Checagem(
                "datas dos eventos", ok, f"esperado {esperado['eventos']}, veio {obtido.eventos}"
            )
        )

    for t in esperado.get("tarefas", []):
        achou = [
            (titulo, prazo) for titulo, prazo in obtido.tarefas if _contem(titulo, t["contem"])
        ]
        ok = any(prazo == t.get("prazo", prazo) for _, prazo in achou)
        checagens.append(Checagem(f"tarefa “{t['contem']}”", ok, f"veio {obtido.tarefas}"))

    for a in esperado.get("aulas", []):
        ok = any(
            _contem(d, a["disciplina"]) and dia == a["dia"] and ini == a["inicio"]
            for d, dia, ini in obtido.aulas
        )
        checagens.append(
            Checagem(f"aula {a['disciplina']} dia {a['dia']}", ok, f"veio {obtido.aulas}")
        )

    for av in esperado.get("avaliacoes", []):
        ok = any(
            _contem(d, av["disciplina"]) and tipo == av["tipo"] and data == av["data"]
            for d, tipo, data in obtido.avaliacoes
        )
        checagens.append(Checagem(f"{av['tipo']} em {av['data']}", ok, f"veio {obtido.avaliacoes}"))

    for meta in esperado.get("metas", []):
        ok = any(_contem(m, meta) for m in obtido.metas)
        checagens.append(Checagem(f"meta {meta}", ok, f"veio {obtido.metas}"))

    if "blocos_minimo" in esperado:
        ok = obtido.eventos_estudo >= esperado["blocos_minimo"]
        checagens.append(Checagem("blocos de estudo", ok, f"{obtido.eventos_estudo} blocos"))

    if esperado.get("sem_proposta"):
        ok = not obtido.eventos and not obtido.eventos_estudo
        checagens.append(Checagem("nada inventado na agenda", ok, f"eventos {obtido.eventos}"))

    return checagens
