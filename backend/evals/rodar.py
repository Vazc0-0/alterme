"""Roda os cenários contra o Gemini DE VERDADE e gera um relatório.

Uso (na pasta backend, com o .venv ativo):
    python -m evals.rodar                         # modelos do .env
    python -m evals.rodar --modelo gemini-flash-lite-latest --sem-reserva
    python -m evals.rodar --filtro faculdade

Usa a sua GEMINI_API_KEY. Não toca no seu Google Calendar nem no seu banco: a agenda é
vazia e o banco é temporário, em memória.
"""

import argparse
import asyncio
import time
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from alterme.config import get_settings
from alterme.llm.gemini import ModeloGemini
from alterme.memoria import (
    RepositorioEstudos,
    RepositorioFaculdade,
    RepositorioPropostas,
    RepositorioTarefas,
    criar_banco,
)
from alterme.nucleo import MensagemEntrada
from alterme.nucleo.processador import Nucleo
from alterme.orquestrador.roteador import Roteamento
from evals.verificar import Obtido, verificar

PASTA = Path(__file__).parent
FUSO = ZoneInfo("America/Sao_Paulo")
AGORA = datetime(2026, 11, 27, 9, 0, tzinfo=FUSO)  # sexta-feira


class AgendaVazia:
    async def listar_eventos(self, inicio, fim):
        return []

    async def criar_evento(self, evento):  # nunca é chamado nos evals
        raise RuntimeError("evals não criam eventos")


class ModeloGravador:
    """Repassa para o Gemini e guarda o roteamento para conferir os agentes."""

    def __init__(self, modelo) -> None:
        self._modelo = modelo
        self.roteamento: Roteamento | None = None

    async def gerar(self, *, instrucoes, mensagem, esquema):
        resultado = await self._modelo.gerar(
            instrucoes=instrucoes, mensagem=mensagem, esquema=esquema
        )
        if esquema is Roteamento:
            self.roteamento = resultado
        return resultado


async def rodar_cenario(cenario: dict, modelos: list[str], chave: str) -> tuple[Obtido, float, str]:
    gravador = ModeloGravador(ModeloGemini(api_key=chave, modelos=modelos))
    engine = criar_banco("sqlite://")
    faculdade, estudos, tarefas = (
        RepositorioFaculdade(engine),
        RepositorioEstudos(engine),
        RepositorioTarefas(engine),
    )
    nucleo = Nucleo(
        modelo=gravador,
        calendario=AgendaVazia(),
        propostas=RepositorioPropostas(engine),
        tarefas=tarefas,
        faculdade=faculdade,
        estudos=estudos,
        fuso=FUSO,
        relogio=lambda: AGORA,
    )
    inicio = time.perf_counter()
    resposta = await nucleo.processar(
        MensagemEntrada(
            canal="eval",
            usuario_id="eval",
            texto=cenario["mensagem"],
            recebida_em=datetime.now(UTC),
        )
    )
    segundos = time.perf_counter() - inicio

    eventos = [e for p in resposta.propostas for e in p.eventos]
    estudo = [e for e in eventos if e.titulo.startswith("📚")]
    outros = [e for e in eventos if not e.titulo.startswith("📚")]
    obtido = Obtido(
        agentes=[p.agente for p in (gravador.roteamento.partes if gravador.roteamento else [])],
        eventos=[e.inicio.strftime("%Y-%m-%dT%H:%M") for e in outros],
        eventos_estudo=len(estudo),
        tarefas=[
            (t.tarefa.titulo, t.tarefa.prazo.isoformat() if t.tarefa.prazo else "")
            for t in resposta.tarefas
        ],
        aulas=[(a.disciplina, a.dia_semana, a.inicio) for a in faculdade.aulas()],
        avaliacoes=[
            (a.disciplina, a.tipo, a.data.isoformat())
            for a in faculdade.proximas_avaliacoes(AGORA.date(), dias=365)
        ],
        metas=[m.titulo for m in estudos.metas_ativas()],
    )
    return obtido, segundos, resposta.texto


def carregar_cenarios(filtro: str | None = None) -> list[dict]:
    with open(PASTA / "cenarios.toml", "rb") as arquivo:
        cenarios = tomllib.load(arquivo)["cenario"]
    return [c for c in cenarios if not filtro or filtro.lower() in c["nome"].lower()]


async def principal(args) -> int:
    settings = get_settings()
    modelos = [args.modelo] if args.modelo else [settings.gemini_modelo]
    if not args.sem_reserva:
        modelos += settings.gemini_modelos_reserva
    cenarios = carregar_cenarios(args.filtro)
    linhas, total_ok, total = [], 0, 0

    print(f"Rodando {len(cenarios)} cenários com {modelos}…\n")
    for i, cenario in enumerate(cenarios):
        if i:
            await asyncio.sleep(args.pausa)  # respeita o limite do plano gratuito
        try:
            obtido, segundos, texto = await rodar_cenario(cenario, modelos, settings.gemini_api_key)
            checagens = verificar(cenario, obtido)
        except Exception as erro:  # noqa: BLE001
            checagens, segundos = [], 0.0
            print(f"✗ {cenario['nome']}: ERRO {erro}")
            linhas.append(f"| ✗ | {cenario['nome']} | erro: {erro} | – |")
            total += 1
            continue
        passou = all(c.ok for c in checagens)
        total_ok += sum(c.ok for c in checagens)
        total += len(checagens)
        simbolo = "✓" if passou else "✗"
        falhas = "; ".join(f"{c.nome}: {c.detalhe}" for c in checagens if not c.ok)
        print(f"{simbolo} {cenario['nome']} ({segundos:.1f}s){'  → ' + falhas if falhas else ''}")
        linhas.append(f"| {simbolo} | {cenario['nome']} | {falhas or 'ok'} | {segundos:.1f}s |")

    nota = 100 * total_ok / total if total else 0
    print(f"\nChecagens certas: {total_ok}/{total} ({nota:.0f}%)")

    args.saida.mkdir(parents=True, exist_ok=True)
    arquivo = args.saida / f"{datetime.now():%Y-%m-%d_%H%M}_{modelos[0]}.md"
    arquivo.write_text(
        f"# Evals — {datetime.now():%d/%m/%Y %H:%M}\n\n"
        f"- Modelos: {', '.join(modelos)}\n"
        f"- Checagens certas: **{total_ok}/{total} ({nota:.0f}%)**\n\n"
        "| | Cenário | Falhas | Tempo |\n|---|---|---|---|\n" + "\n".join(linhas) + "\n",
        encoding="utf-8",
    )
    print(f"Relatório: {arquivo}")
    return 0 if total_ok == total else 1


def main() -> None:
    parser = argparse.ArgumentParser(description="Evals do AlterMe")
    parser.add_argument("--modelo", help="modelo principal (padrão: GEMINI_MODELO do .env)")
    parser.add_argument("--sem-reserva", action="store_true", help="não usa modelos de reserva")
    parser.add_argument("--filtro", help="roda só cenários cujo nome contém este texto")
    parser.add_argument("--pausa", type=float, default=2.0, help="segundos entre cenários")
    parser.add_argument("--saida", type=Path, default=PASTA / "resultados")
    raise SystemExit(asyncio.run(principal(parser.parse_args())))


if __name__ == "__main__":
    main()
