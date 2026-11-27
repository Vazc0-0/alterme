from datetime import UTC, date, datetime, time

from alterme.agentes.estudos.modelos import AcaoEstudo, InterpretacaoEstudos
from alterme.agentes.faculdade.modelos import AcaoFaculdade, InterpretacaoFaculdade
from alterme.nucleo import MensagemEntrada
from alterme.nucleo.modelos import MetaEstudo, ProgressoMeta
from alterme.nucleo.processador import montar_resumo
from alterme.validacao.estudos import JANELAS_PADRAO, Intervalo, ler_janelas, planejar_blocos
from tests.conftest import AGORA, FUSO, CalendarioFalso, existente, roteamento


def _msg(texto: str) -> MensagemEntrada:
    return MensagemEntrada(
        canal="teste", usuario_id="1", texto=texto, recebida_em=datetime.now(UTC)
    )


def _est(*acoes, mensagem="Bora!") -> InterpretacaoEstudos:
    return InterpretacaoEstudos(acoes=list(acoes), mensagem=mensagem)


def _progresso(feito=0, alvo=240, titulo="AZ-900", id_=1):
    return ProgressoMeta(
        meta=MetaEstudo(id=id_, titulo=titulo, horas_semana=alvo / 60),
        minutos_semana=feito,
        minutos_alvo=alvo,
    )


# ── planejador ──────────────────────────────────────────────────────────────


def test_ler_janelas():
    janelas = ler_janelas(JANELAS_PADRAO)
    assert janelas[0] == [(time(6, 30), time(8, 0)), (time(19, 0), time(23, 0))]
    assert janelas[6] == [(time(9, 0), time(12, 0)), (time(14, 0), time(18, 0))]


def test_planejador_respeita_ocupado_folga_e_limite_diario():
    janelas = ler_janelas("5=09:00-13:00")  # só sábado de manhã
    ocupado = [
        Intervalo(
            datetime(2026, 11, 28, 10, 0, tzinfo=FUSO), datetime(2026, 11, 28, 10, 30, tzinfo=FUSO)
        )
    ]
    blocos = planejar_blocos(
        progresso=[_progresso()], ocupados=ocupado, agora=AGORA, janelas=janelas
    )
    horarios = [(b.inicio.strftime("%d %H:%M"), b.fim.strftime("%H:%M")) for b in blocos]
    # 09:00 não cabe (ocupado 10:00 com 15 min de folga); 10:45 → arredonda 11:00; máx 2/dia
    assert horarios == [("28 11:00", "12:00")]


def test_planejador_alterna_metas_e_para_quando_cumpre():
    janelas = ler_janelas(JANELAS_PADRAO)
    progresso = [_progresso(feito=120, alvo=240), _progresso(alvo=60, titulo="Portfólio", id_=2)]
    blocos = planejar_blocos(progresso=progresso, ocupados=[], agora=AGORA, janelas=janelas)
    assert [b.titulo for b in blocos] == [
        "📚 Estudar AZ-900",
        "📚 Estudar Portfólio",
        "📚 Estudar AZ-900",
    ]
    assert all(b.inicio.minute in (0, 30) for b in blocos)
    assert blocos[0].inicio > AGORA


def test_planejador_sem_nada_a_fazer():
    assert (
        planejar_blocos(
            progresso=[_progresso(feito=300)],
            ocupados=[],
            agora=AGORA,
            janelas=ler_janelas(JANELAS_PADRAO),
        )
        == []
    )


# ── agente pelo núcleo ──────────────────────────────────────────────────────


async def test_criar_meta_e_planejar_evita_agenda_e_aulas(montar_nucleo):
    # sábado 09–10 ocupado na agenda; sábado tem aula 14–18 cadastrada
    cal = CalendarioFalso([existente("Dentista", "2026-11-28T09:00", "2026-11-28T10:00")])
    nucleo, _, _ = montar_nucleo(
        calendario=cal,
        rota=roteamento(
            ("faculdade", "aula sábado"), ("estudos", "AZ-900 3h por semana e planeja")
        ),
        faculdade=InterpretacaoFaculdade(
            acoes=[
                AcaoFaculdade(
                    tipo="cadastrar_aula",
                    disciplina="Lab",
                    dia_semana="sábado",
                    inicio="14:00",
                    fim="18:00",
                )
            ],
            mensagem="",
        ),
        estudos=_est(
            AcaoEstudo(tipo="criar_meta", titulo="AZ-900", horas_semana=3),
            AcaoEstudo(tipo="planejar"),
        ),
    )
    resposta = await nucleo.processar(_msg("..."))
    assert "Meta criada: AZ-900, 3h" in resposta.texto
    blocos = next(p for p in resposta.propostas if p.eventos[0].titulo.startswith("📚")).eventos
    assert len(blocos) == 3
    for b in blocos:
        assert not (b.inicio.date() == date(2026, 11, 28) and b.inicio.hour < 10)
        assert not (b.inicio.date() == date(2026, 11, 28) and 13 <= b.inicio.hour < 18)


async def test_registrar_sessao_e_progresso(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo(rota=roteamento(("estudos", "x")), estudos=_est(mensagem=""))
    meta = nucleo.repo_estudos.criar_meta(titulo="AZ-900", horas_semana=2, prazo=None)
    modelo.respostas[InterpretacaoEstudos] = _est(
        AcaoEstudo(tipo="registrar_sessao", meta_id=meta.id, minutos=90),
        AcaoEstudo(tipo="progresso"),
    )
    resposta = await nucleo.processar(_msg("estudei 1h30 de AZ-900"))
    assert "Registrei 1h30" in resposta.texto
    assert "AZ-900: 1h30 de 2h00" in resposta.texto
    assert "1: AZ-900" in modelo.chamadas_de(InterpretacaoEstudos)[0]["instrucoes"]


async def test_sessao_com_meta_inexistente_ou_tempo_absurdo(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=roteamento(("estudos", "x")),
        estudos=_est(AcaoEstudo(tipo="registrar_sessao", meta_id=99, minutos=60)),
    )
    assert "Não consegui registrar" in (await nucleo.processar(_msg("estudei"))).texto


async def test_meta_repetida_atualiza(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=roteamento(("estudos", "x")),
        estudos=_est(AcaoEstudo(tipo="criar_meta", titulo="az-900", horas_semana=5)),
    )
    nucleo.repo_estudos.criar_meta(titulo="AZ-900", horas_semana=2, prazo=None)
    resposta = await nucleo.processar(_msg("AZ-900 5h por semana"))
    assert "Atualizei" in resposta.texto
    assert [m.horas_semana for m in nucleo.repo_estudos.metas_ativas()] == [5]


async def test_planejar_sem_metas(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        rota=roteamento(("estudos", "x")), estudos=_est(AcaoEstudo(tipo="planejar"))
    )
    resposta = await nucleo.processar(_msg("planeja meus estudos"))
    assert "ainda não tem metas" in resposta.texto
    assert resposta.propostas == []


# ── resumo do dia ───────────────────────────────────────────────────────────


async def test_resumo_do_dia(montar_nucleo):
    cal = CalendarioFalso([existente("Daily", "2026-11-27T09:30", "2026-11-27T09:45")])
    nucleo, _, _ = montar_nucleo(calendario=cal)
    nucleo.repo_tarefas.criar(
        titulo="Pagar luz", categoria="pessoal", prazo=date(2026, 11, 25), prioridade="alta"
    )
    nucleo.repo_faculdade.criar_aula(
        disciplina="GA", dia_semana=4, inicio="19:00", fim="20:40", local=None
    )
    nucleo.repo_faculdade.criar_avaliacao(
        disciplina="ED",
        tipo="prova",
        data=date(2026, 11, 28),
        hora=None,
        descricao=None,
        tarefa_id=None,
    )
    nucleo.repo_estudos.criar_meta(titulo="AZ-900", horas_semana=4, prazo=None)

    hoje = await nucleo.hoje()
    assert hoje.resumo == (
        "Bom dia! Hoje: 1 compromisso pela frente (próximo: Daily às 09:30); aula de GA às 19:00; "
        "1 tarefa atrasada; prova de ED amanhã; faltam 4h00 de AZ-900 na semana."
    )
    assert hoje.estudos[0].minutos_alvo == 240


def test_resumo_dia_livre():
    from alterme.nucleo.modelos import Hoje

    vazio = Hoje(data=date(2026, 11, 27), eventos=[], tarefas=[])
    assert montar_resumo(vazio, datetime(2026, 11, 27, 20, 0, tzinfo=FUSO)).startswith(
        "Boa noite! Dia livre"
    )
