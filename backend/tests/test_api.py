import pytest
from fastapi.testclient import TestClient

from alterme import __version__
from alterme.api.dependencias import obter_nucleo
from alterme.api.main import app
from alterme.config import Settings, get_settings
from tests.conftest import evento, interpretacao

TOKEN = "token-de-teste"


@pytest.fixture
def cliente(montar_nucleo):
    nucleo, _, calendario = montar_nucleo(interpretacao(evento()))
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, api_token=TOKEN)
    app.dependency_overrides[obter_nucleo] = lambda: nucleo
    with TestClient(app) as c:
        c.calendario = calendario
        yield c
    app.dependency_overrides.clear()


def _auth(token: str = TOKEN) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_health_e_publico(cliente):
    resposta = cliente.get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok", "versao": __version__}


def test_mensagem_sem_token(cliente):
    assert cliente.post("/v1/mensagens", json={"texto": "oi"}).status_code == 401


def test_mensagem_com_token_errado(cliente):
    resposta = cliente.post("/v1/mensagens", json={"texto": "oi"}, headers=_auth("errado"))
    assert resposta.status_code == 401


def test_mensagem_vazia_e_rejeitada(cliente):
    assert cliente.post("/v1/mensagens", json={"texto": ""}, headers=_auth()).status_code == 422


def test_fluxo_completo_propor_e_aprovar(cliente):
    resposta = cliente.post(
        "/v1/mensagens", json={"texto": "reunião amanhã às 10h"}, headers=_auth()
    )
    assert resposta.status_code == 200
    proposta = resposta.json()["proposta"]
    assert proposta["status"] == "pendente"
    assert proposta["eventos"][0]["inicio"] == "2026-11-28T10:00:00-03:00"

    aprovada = cliente.post(f"/v1/propostas/{proposta['id']}/aprovar", headers=_auth())
    assert aprovada.status_code == 200
    assert "Pronto" in aprovada.json()["texto"]
    assert len(cliente.calendario.criados) == 1

    de_novo = cliente.post(f"/v1/propostas/{proposta['id']}/aprovar", headers=_auth())
    assert de_novo.status_code == 409


def test_recusar(cliente):
    proposta = cliente.post(
        "/v1/mensagens", json={"texto": "reunião amanhã às 10h"}, headers=_auth()
    ).json()["proposta"]
    resposta = cliente.post(f"/v1/propostas/{proposta['id']}/recusar", headers=_auth())
    assert resposta.status_code == 200
    assert cliente.calendario.criados == []


def test_aprovar_exige_token(cliente):
    assert cliente.post("/v1/propostas/qualquer/aprovar").status_code == 401


def test_proposta_inexistente(cliente):
    assert cliente.post("/v1/propostas/nao-existe/recusar", headers=_auth()).status_code == 404


def test_falha_fechada_sem_token_configurado(cliente):
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, api_token="")
    resposta = cliente.post("/v1/mensagens", json={"texto": "oi"}, headers=_auth())
    assert resposta.status_code == 503


def test_cors_permite_expo_web(cliente):
    resposta = cliente.options(
        "/v1/mensagens",
        headers={
            "Origin": "http://localhost:8081",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert resposta.status_code == 200
    assert resposta.headers["access-control-allow-origin"] == "http://localhost:8081"


def test_cors_aceita_outra_porta_local_em_dev(cliente):
    resposta = cliente.options(
        "/v1/mensagens",
        headers={
            "Origin": "http://127.0.0.1:8082",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert resposta.status_code == 200


def test_cors_recusa_site_externo(cliente):
    resposta = cliente.options(
        "/v1/mensagens",
        headers={"Origin": "https://site-malicioso.com", "Access-Control-Request-Method": "POST"},
    )
    assert resposta.status_code == 400


def test_hoje_e_concluir_tarefa(cliente):
    nucleo = app.dependency_overrides[obter_nucleo]()
    tarefa = nucleo.repo_tarefas.criar(
        titulo="Estudar GA", categoria="faculdade", prazo=None, prioridade="alta"
    )
    hoje = cliente.get("/v1/hoje", headers=_auth())
    assert hoje.status_code == 200
    assert hoje.json()["tarefas"][0]["titulo"] == "Estudar GA"

    feita = cliente.post(f"/v1/tarefas/{tarefa.id}/concluir", headers=_auth())
    assert feita.status_code == 200
    assert feita.json()["status"] == "concluida"
    assert cliente.get("/v1/tarefas", headers=_auth()).json() == []
    assert cliente.post("/v1/tarefas/999/concluir", headers=_auth()).status_code == 404


def test_hoje_exige_token(cliente):
    assert cliente.get("/v1/hoje").status_code == 401


def test_faculdade_endpoint(cliente):
    resposta = cliente.get("/v1/faculdade", headers=_auth())
    assert resposta.status_code == 200
    assert resposta.json() == {"aulas": [], "avaliacoes": []}
    assert cliente.get("/v1/faculdade").status_code == 401


def test_request_id_e_metricas(cliente):
    from alterme.observabilidade import metricas

    metricas.reiniciar()
    resposta = cliente.get("/health", headers={"X-Request-ID": "meu-id"})
    assert resposta.headers["X-Request-ID"] == "meu-id"
    painel = cliente.get("/v1/metricas", headers=_auth()).json()
    assert painel["http"]["GET /health"]["total"] == 1
    assert cliente.get("/v1/metricas").status_code == 401
