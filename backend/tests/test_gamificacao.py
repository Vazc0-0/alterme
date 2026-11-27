from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from alterme.api.dependencias import obter_nucleo
from alterme.api.main import app
from alterme.config import Settings, get_settings
from alterme.gamificacao import calcular_jogador, nivel_do_xp, sequencia, xp_para_subir
from tests.conftest import AGORA

HOJE = AGORA.date()
TOKEN = "token-de-teste"


def test_curva_de_nivel():
    assert xp_para_subir(1) == 100
    assert xp_para_subir(2) == 150
    assert nivel_do_xp(0) == (1, 0, 100)
    assert nivel_do_xp(99) == (1, 99, 100)
    assert nivel_do_xp(100) == (2, 0, 150)
    assert nivel_do_xp(260) == (3, 10, 200)
    assert nivel_do_xp(-5) == (1, 0, 100)


def test_sequencia_conta_ate_ontem_se_ainda_nao_estudou_hoje():
    ontem = HOJE - timedelta(days=1)
    dias = {ontem, ontem - timedelta(days=1), ontem - timedelta(days=3)}
    assert sequencia(dias, HOJE) == 2
    assert sequencia(dias | {HOJE}, HOJE) == 3
    assert sequencia({HOJE - timedelta(days=2)}, HOJE) == 0
    assert sequencia(set(), HOJE) == 0


def test_xp_vem_de_minutos_e_tarefas():
    j = calcular_jogador(minutos=90, tarefas_concluidas=2, dias_com_estudo={HOJE}, hoje=HOJE)
    assert j.xp_total == 130
    assert (j.nivel, j.xp_no_nivel, j.xp_proximo) == (2, 30, 150)
    assert j.estudou_hoje and j.sequencia_dias == 1


async def test_jogador_no_nucleo_e_no_hoje(montar_nucleo):
    nucleo, _, _ = montar_nucleo()
    meta = nucleo.repo_estudos.criar_meta(titulo="AZ-900", horas_semana=3, prazo=None)
    nucleo.repo_estudos.registrar_sessao(meta_id=meta.id, data=HOJE, minutos=60)
    nucleo.repo_estudos.registrar_sessao(meta_id=meta.id, data=HOJE - timedelta(days=1), minutos=45)
    t = nucleo.repo_tarefas.criar(
        titulo="Lista", categoria="diaria", prazo=None, prioridade="media"
    )
    nucleo.concluir_tarefa(t.id)

    hoje = await nucleo.hoje()
    assert hoje.jogador.xp_total == 125
    assert hoje.jogador.sequencia_dias == 2
    assert hoje.jogador.tarefas_concluidas == 1


async def test_chefao_mostra_status_da_missao(montar_nucleo):
    nucleo, _, _ = montar_nucleo()
    t = nucleo.repo_tarefas.criar(
        titulo="Estudar pra prova de GA", categoria="faculdade", prazo=None, prioridade="alta"
    )
    nucleo.repo_faculdade.criar_avaliacao(
        disciplina="GA",
        tipo="prova",
        data=HOJE + timedelta(days=5),
        hora=None,
        descricao=None,
        tarefa_id=t.id,
    )
    nucleo.repo_faculdade.criar_avaliacao(
        disciplina="ED",
        tipo="trabalho",
        data=HOJE + timedelta(days=2),
        hora=None,
        descricao=None,
        tarefa_id=None,
    )
    av = {a.disciplina: a for a in nucleo.faculdade().avaliacoes}
    assert av["GA"].missao_concluida is False
    assert av["ED"].missao_concluida is None
    nucleo.concluir_tarefa(t.id)
    assert {a.disciplina: a for a in nucleo.faculdade().avaliacoes}["GA"].missao_concluida


async def test_painel_de_estudos_sugere_sem_criar_proposta(montar_nucleo):
    nucleo, _, _ = montar_nucleo()
    vazio = await nucleo.painel_estudos()
    assert vazio.sugestoes == [] and vazio.progresso == []

    nucleo.repo_estudos.criar_meta(titulo="AZ-900", horas_semana=3, prazo=None)
    painel = await nucleo.painel_estudos()
    assert painel.sugestoes
    assert all(s.inicio > AGORA for s in painel.sugestoes)
    assert nucleo._propostas.obter("qualquer") is None


@pytest.fixture
def cliente(montar_nucleo):
    nucleo, _, _ = montar_nucleo()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, api_token=TOKEN)
    app.dependency_overrides[obter_nucleo] = lambda: nucleo
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


AUTH = {"Authorization": f"Bearer {TOKEN}"}


def test_api_perfil_padrao_salvar_e_validar(cliente):
    assert cliente.get("/v1/perfil").status_code == 401
    perfil = cliente.get("/v1/perfil", headers=AUTH).json()
    assert perfil["avatar"]["rosto"] == "visor"
    assert perfil["jogador"]["nivel"] == 1

    novo = {**perfil["avatar"], "nome": "GABS", "rosto": "olhos", "acessorio": "coroa"}
    salvo = cliente.put("/v1/perfil/avatar", json=novo, headers=AUTH)
    assert salvo.status_code == 200
    assert cliente.get("/v1/perfil", headers=AUTH).json()["avatar"]["nome"] == "GABS"

    ruim = cliente.put("/v1/perfil/avatar", json={**novo, "capuz": "dourado"}, headers=AUTH)
    assert ruim.status_code == 422
    longo = cliente.put("/v1/perfil/avatar", json={**novo, "nome": "x" * 30}, headers=AUTH)
    assert longo.status_code == 422


def test_api_estudos(cliente):
    resposta = cliente.get("/v1/estudos", headers=AUTH)
    assert resposta.status_code == 200
    assert resposta.json()["jogador"]["xp_total"] == 0


def test_cors_libera_put_do_personagem(cliente):
    resposta = cliente.options(
        "/v1/perfil/avatar",
        headers={
            "Origin": "http://localhost:8081",
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert resposta.status_code == 200
    assert "PUT" in resposta.headers["access-control-allow-methods"]
