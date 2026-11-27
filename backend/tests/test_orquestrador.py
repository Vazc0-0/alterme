from datetime import UTC, date, datetime

from alterme.agentes.agenda.modelos import InterpretacaoAgenda
from alterme.agentes.tarefas.modelos import AcaoTarefa, InterpretacaoTarefas
from alterme.llm import ErroLLM
from alterme.nucleo import MensagemEntrada
from alterme.orquestrador.roteador import Roteamento
from tests.conftest import evento, interpretacao, roteamento, tarefas_resp


def _msg(texto: str) -> MensagemEntrada:
    return MensagemEntrada(
        canal="teste", usuario_id="1", texto=texto, recebida_em=datetime.now(UTC)
    )


async def test_mensagem_mista_vai_para_os_dois_agentes(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo(
        resposta=interpretacao(evento(), mensagem="Separei a reunião."),
        rota=roteamento(
            ("agenda", "reunião amanhã às 10h"), ("tarefas", "entregar o trabalho de ED sexta")
        ),
        tarefas=tarefas_resp(
            AcaoTarefa(
                tipo="criar",
                titulo="Entregar trabalho de ED",
                categoria="faculdade",
                prazo="2026-12-04",
                prioridade="alta",
            ),
            mensagem="Anotei o trabalho.",
        ),
    )
    resposta = await nucleo.processar(
        _msg("reunião amanhã às 10h e entregar o trabalho de ED sexta")
    )

    # cada agente recebeu só o seu pedaço
    assert modelo.chamadas_de(InterpretacaoAgenda)[0]["mensagem"] == "reunião amanhã às 10h"
    assert (
        modelo.chamadas_de(InterpretacaoTarefas)[0]["mensagem"] == "entregar o trabalho de ED sexta"
    )
    # resposta única, na ordem das partes
    assert resposta.texto.index("Separei a reunião") < resposta.texto.index("Anotei o trabalho")
    assert resposta.proposta is not None
    assert resposta.tarefas[0].acao == "criada"
    assert resposta.tarefas[0].tarefa.prazo == date(2026, 12, 4)
    assert nucleo.repo_tarefas.pendentes()[0].titulo == "Entregar trabalho de ED"


async def test_conversa_usa_resposta_do_roteador_sem_chamar_agentes(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo(
        rota=roteamento(("conversa", "valeu!"), conversa="Por nada! 😉")
    )
    resposta = await nucleo.processar(_msg("valeu!"))
    assert resposta.texto == "Por nada! 😉"
    assert len(modelo.chamadas) == 1  # só o roteador


async def test_roteador_junta_partes_repetidas(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo(
        rota=roteamento(("tarefas", "comprar pão"), ("tarefas", "pagar a luz")),
        tarefas=tarefas_resp(mensagem="Ok"),
    )
    await nucleo.processar(_msg("comprar pão e pagar a luz"))
    chamadas = modelo.chamadas_de(InterpretacaoTarefas)
    assert len(chamadas) == 1
    assert chamadas[0]["mensagem"] == "comprar pão pagar a luz"


async def test_erro_no_roteador(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo()
    modelo.respostas[Roteamento] = ErroLLM("sobrecarregado")
    resposta = await nucleo.processar(_msg("qualquer coisa"))
    assert "sobrecarregado" in resposta.texto


async def test_erro_em_um_agente_nao_derruba_o_outro(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        resposta=ErroLLM("agenda fora"),
        rota=roteamento(("agenda", "reunião às 10h"), ("tarefas", "estudar AZ-900")),
        tarefas=tarefas_resp(AcaoTarefa(tipo="criar", titulo="Estudar AZ-900", categoria="estudo")),
    )
    resposta = await nucleo.processar(_msg("reunião às 10h e estudar AZ-900"))
    assert "agenda fora" in resposta.texto
    assert resposta.tarefas[0].tarefa.titulo == "Estudar AZ-900"
