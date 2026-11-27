from datetime import UTC, date, datetime

from alterme.agentes.faculdade.modelos import AcaoFaculdade, InterpretacaoFaculdade
from alterme.nucleo import MensagemEntrada
from alterme.validacao.faculdade import fim_do_semestre, ler_hora, proxima_data
from tests.conftest import evento, interpretacao, roteamento


def _msg(texto: str) -> MensagemEntrada:
    return MensagemEntrada(
        canal="teste", usuario_id="1", texto=texto, recebida_em=datetime.now(UTC)
    )


def _fac(*acoes, mensagem="Certo!") -> InterpretacaoFaculdade:
    return InterpretacaoFaculdade(acoes=list(acoes), mensagem=mensagem)


def _aula(disciplina="GA", dia="segunda", inicio="19:00", fim="20:40"):
    return AcaoFaculdade(
        tipo="cadastrar_aula", disciplina=disciplina, dia_semana=dia, inicio=inicio, fim=fim
    )


def _prova(disciplina="ED", data="2026-12-03", hora=None, tipo="prova"):
    return AcaoFaculdade(
        tipo="registrar_avaliacao", disciplina=disciplina, avaliacao=tipo, data=data, hora=hora
    )


# ── regras ──────────────────────────────────────────────────────────────────


def test_ler_hora():
    assert ler_hora("19h").hour == 19
    assert ler_hora("19h30").minute == 30
    assert ler_hora("7:05").minute == 5
    assert ler_hora("25:00") is None
    assert ler_hora("noite") is None


def test_proxima_data_e_fim_do_semestre():
    sexta = date(2026, 11, 27)
    assert proxima_data(4, sexta) == sexta  # sexta conta hoje
    assert proxima_data(0, sexta) == date(2026, 11, 30)
    assert fim_do_semestre(sexta) == date(2026, 12, 20)
    assert fim_do_semestre(date(2026, 3, 1)) == date(2026, 6, 30)
    assert fim_do_semestre(sexta, date(2026, 12, 15)) == date(2026, 12, 15)


# ── agente pelo núcleo ──────────────────────────────────────────────────────


async def test_cadastrar_aula_salva_e_propoe_evento_semanal(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=roteamento(("faculdade", "GA segunda e quarta 19h")),
        faculdade=_fac(_aula(dia="segunda"), _aula(dia="quarta", fim=None)),
    )
    resposta = await nucleo.processar(_msg("GA segunda e quarta 19h"))

    aulas = nucleo.repo_faculdade.aulas()
    assert [(a.dia_semana, a.inicio, a.fim) for a in aulas] == [
        (0, "19:00", "20:40"),
        (2, "19:00", "20:40"),
    ]
    eventos = resposta.proposta.eventos
    assert eventos[0].titulo == "Aula de GA"
    assert eventos[0].inicio.isoformat() == "2026-11-30T19:00:00-03:00"
    assert eventos[0].recorrencia.startswith("FREQ=WEEKLY;UNTIL=20261221")
    assert eventos[1].inicio.date() == date(2026, 12, 2)


async def test_aula_repetida_nao_duplica(montar_nucleo):
    nucleo, _, _ = montar_nucleo(rota=roteamento(("faculdade", "x")), faculdade=_fac(_aula()))
    await nucleo.processar(_msg("GA segunda 19h"))
    resposta = await nucleo.processar(_msg("GA segunda 19h"))
    assert len(nucleo.repo_faculdade.aulas()) == 1
    assert "já estava na grade" in resposta.texto
    assert resposta.proposta is None


async def test_aula_sem_horario_pergunta(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=roteamento(("faculdade", "x")),
        faculdade=_fac(AcaoFaculdade(tipo="cadastrar_aula", disciplina="GA", dia_semana="segunda")),
    )
    resposta = await nucleo.processar(_msg("tenho GA segunda"))
    assert nucleo.repo_faculdade.aulas() == []
    assert "Faltou" in resposta.texto


async def test_prova_cria_tarefa_e_avaliacao(montar_nucleo):
    nucleo, _, _ = montar_nucleo(rota=roteamento(("faculdade", "x")), faculdade=_fac(_prova()))
    resposta = await nucleo.processar(_msg("prova de ED quinta"))

    tarefa = resposta.tarefas[0].tarefa
    assert tarefa.titulo == "Estudar para a prova de ED"
    assert tarefa.prazo == date(2026, 12, 3)
    assert tarefa.prioridade == "alta"  # faltam 6 dias
    avaliacao = nucleo.repo_faculdade.proximas_avaliacoes(date(2026, 11, 27))[0]
    assert (avaliacao.tipo, avaliacao.tarefa_id) == ("prova", tarefa.id)
    assert resposta.proposta is None  # sem hora, nada vai pra agenda


async def test_prova_com_hora_vira_evento(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=roteamento(("faculdade", "x")), faculdade=_fac(_prova(hora="19h", data="2026-12-20"))
    )
    resposta = await nucleo.processar(_msg("prova de ED dia 20 às 19h"))
    assert resposta.tarefas[0].tarefa.prioridade == "media"
    evento_prova = resposta.proposta.eventos[0]
    assert evento_prova.titulo == "Prova de ED"
    assert (evento_prova.fim - evento_prova.inicio).seconds == 2 * 3600


async def test_avaliacao_no_passado_e_recusada(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=roteamento(("faculdade", "x")), faculdade=_fac(_prova(data="2026-11-20"))
    )
    resposta = await nucleo.processar(_msg("prova dia 20"))
    assert "já passou" in resposta.texto
    assert nucleo.repo_tarefas.pendentes() == []


async def test_agenda_e_faculdade_na_mesma_mensagem_geram_duas_propostas(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        resposta=interpretacao(evento()),
        rota=roteamento(("agenda", "reunião amanhã 10h"), ("faculdade", "GA segunda 19h")),
        faculdade=_fac(_aula()),
    )
    resposta = await nucleo.processar(_msg("reunião amanhã 10h e GA segunda 19h"))
    assert len(resposta.propostas) == 2
    assert resposta.proposta == resposta.propostas[0]


async def test_listar_e_hoje(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=roteamento(("faculdade", "x")),
        faculdade=_fac(
            _aula(dia="sexta", disciplina="Discreta"), _prova(), AcaoFaculdade(tipo="listar")
        ),
    )
    resposta = await nucleo.processar(_msg("..."))
    assert "sexta 19:00–20:40: Discreta" in resposta.texto
    assert "prova de ED: 03/12 (em 6 dias)" in resposta.texto

    hoje = await nucleo.hoje()  # hoje é sexta
    assert [a.disciplina for a in hoje.aulas] == ["Discreta"]
    assert [a.disciplina for a in hoje.avaliacoes] == ["ED"]
    assert nucleo.faculdade().aulas[0].disciplina == "Discreta"
