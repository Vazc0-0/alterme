from datetime import UTC, date, datetime

from alterme.agentes.tarefas.modelos import AcaoTarefa, InterpretacaoTarefas
from alterme.memoria import RepositorioPropostas, RepositorioTarefas, criar_banco
from alterme.nucleo import MensagemEntrada
from tests.conftest import evento, roteamento, tarefas_resp


def _msg(texto: str) -> MensagemEntrada:
    return MensagemEntrada(
        canal="teste", usuario_id="1", texto=texto, recebida_em=datetime.now(UTC)
    )


def _so_tarefas(texto: str):
    return roteamento(("tarefas", texto))


async def test_concluir_tarefa_pelo_chat(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo(
        rota=_so_tarefas("terminei o trabalho"),
        tarefas=tarefas_resp(mensagem="Boa!"),
    )
    tarefa = nucleo.repo_tarefas.criar(
        titulo="Entregar trabalho de ED", categoria="faculdade", prazo=None, prioridade="alta"
    )
    modelo.respostas[InterpretacaoTarefas] = tarefas_resp(
        AcaoTarefa(tipo="concluir", tarefa_id=tarefa.id), mensagem="Boa!"
    )

    resposta = await nucleo.processar(_msg("terminei o trabalho de ED"))

    # o agente recebeu a lista de pendentes com o id
    assert (
        f"{tarefa.id}: Entregar trabalho de ED"
        in modelo.chamadas_de(InterpretacaoTarefas)[0]["instrucoes"]
    )
    assert resposta.tarefas[0].acao == "concluida"
    assert nucleo.repo_tarefas.pendentes() == []


async def test_nao_conclui_id_inventado(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=_so_tarefas("terminei"),
        tarefas=tarefas_resp(AcaoTarefa(tipo="concluir", tarefa_id=999)),
    )
    resposta = await nucleo.processar(_msg("terminei aquilo"))
    assert resposta.tarefas == []
    assert "Não achei" in resposta.texto


async def test_listar_pendentes_com_prazos(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=_so_tarefas("o que tenho pendente?"),
        tarefas=tarefas_resp(AcaoTarefa(tipo="listar"), mensagem="Aqui vai:"),
    )
    repo = nucleo.repo_tarefas
    repo.criar(
        titulo="Pagar a luz", categoria="pessoal", prazo=date(2026, 11, 25), prioridade="alta"
    )
    repo.criar(
        titulo="Estudar GA", categoria="faculdade", prazo=date(2026, 11, 27), prioridade="media"
    )
    repo.criar(titulo="Ler artigo", categoria="estudo", prazo=None, prioridade="baixa")

    texto = (await nucleo.processar(_msg("o que tenho pendente?"))).texto
    assert "3 pendente" in texto
    assert "Pagar a luz (atrasada, era 25/11)" in texto
    assert "Estudar GA (hoje)" in texto
    # ordem: prazo mais próximo primeiro, sem prazo no fim
    assert texto.index("Pagar a luz") < texto.index("Estudar GA") < texto.index("Ler artigo")


async def test_prazo_invalido_cria_sem_prazo(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=_so_tarefas("x"),
        tarefas=tarefas_resp(AcaoTarefa(tipo="criar", titulo="Revisar", prazo="semana que vem")),
    )
    resposta = await nucleo.processar(_msg("revisar semana que vem"))
    assert resposta.tarefas[0].tarefa.prazo is None
    assert "Não entendi o prazo" in resposta.texto


async def test_hoje_traz_eventos_e_tarefas(montar_nucleo):
    from tests.conftest import CalendarioFalso, existente

    cal = CalendarioFalso(
        [
            existente("Daily", "2026-11-27T10:00", "2026-11-27T10:15"),
            existente("Amanhã", "2026-11-28T10:00", "2026-11-28T11:00"),
        ]
    )
    nucleo, _, _ = montar_nucleo(calendario=cal)
    nucleo.repo_tarefas.criar(titulo="Estudar", categoria="estudo", prazo=None, prioridade="media")
    hoje = await nucleo.hoje()
    assert hoje.data == date(2026, 11, 27)
    assert [e.titulo for e in hoje.eventos] == ["Daily"]
    assert [t.titulo for t in hoje.tarefas] == ["Estudar"]


def test_dados_sobrevivem_a_reinicio(tmp_path):
    url = f"sqlite:///{(tmp_path / 'teste.db').as_posix()}"
    engine = criar_banco(url)
    RepositorioTarefas(engine).criar(
        titulo="Persistir", categoria="pessoal", prazo=None, prioridade="media"
    )
    from alterme.validacao.agenda import converter
    from tests.conftest import FUSO

    proposta = RepositorioPropostas(engine).criar([converter(evento(), FUSO)])
    engine.dispose()

    engine2 = criar_banco(url)  # "servidor reiniciou"
    assert RepositorioTarefas(engine2).pendentes()[0].titulo == "Persistir"
    recuperada = RepositorioPropostas(engine2).obter(proposta.id)
    assert recuperada is not None
    assert recuperada.eventos[0].inicio.isoformat() == "2026-11-28T10:00:00-03:00"
