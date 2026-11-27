"""Testa o avaliador (sem chamar o Gemini)."""

from evals.rodar import carregar_cenarios
from evals.verificar import Obtido, verificar


def test_cenarios_carregam_e_tem_mensagem():
    cenarios = carregar_cenarios()
    assert len(cenarios) >= 10
    assert all(c["mensagem"] and c["nome"] for c in cenarios)


def test_verificar_acerto_e_erro():
    esperado = {
        "agentes": ["agenda", "tarefas"],
        "eventos": ["2026-11-28T10:00"],
        "tarefas": [{"contem": "relatório", "prazo": "2026-12-04"}],
        "aulas": [{"disciplina": "GA", "dia": 0, "inicio": "19:00"}],
        "metas": ["AZ-900"],
        "blocos_minimo": 2,
    }
    certo = Obtido(
        agentes=["tarefas", "agenda"],
        eventos=["2026-11-28T10:00"],
        tarefas=[("Entregar relatório do estágio", "2026-12-04")],
        aulas=[("GA", 0, "19:00")],
        metas=["AZ-900"],
        eventos_estudo=3,
    )
    assert all(c.ok for c in verificar(esperado, certo))

    errado = Obtido(
        agentes=["agenda"],
        eventos=["2026-11-27T10:00"],
        tarefas=[("Entregar relatório", "2026-11-27")],
    )
    falhas = {c.nome for c in verificar(esperado, errado) if not c.ok}
    assert {"roteamento", "datas dos eventos", "tarefa “relatório”", "meta AZ-900"} <= falhas


def test_sem_proposta():
    assert verificar({"sem_proposta": True}, Obtido())[0].ok
    assert not verificar({"sem_proposta": True}, Obtido(eventos=["x"]))[0].ok


async def test_rodar_cenario_com_modelo_falso(monkeypatch):
    """O pipeline do eval funciona ponta a ponta (com um Gemini falso)."""
    from alterme.agentes.agenda.modelos import EventoExtraido, InterpretacaoAgenda
    from alterme.orquestrador.roteador import Parte, Roteamento
    from evals import rodar

    class GeminiFalso:
        def __init__(self, **_):
            pass

        async def gerar(self, *, instrucoes, mensagem, esquema):
            if esquema is Roteamento:
                return Roteamento(partes=[Parte(agente="agenda", trecho=mensagem)])
            return InterpretacaoAgenda(
                sobre_agenda=True,
                mensagem="ok",
                eventos=[EventoExtraido(titulo="Reunião", inicio="2026-11-28T10:00")],
            )

    monkeypatch.setattr(rodar, "ModeloGemini", GeminiFalso)
    cenario = carregar_cenarios("reunião amanhã")[0]
    obtido, _, _ = await rodar.rodar_cenario(cenario, ["x"], "chave")
    assert all(c.ok for c in verificar(cenario, obtido))
