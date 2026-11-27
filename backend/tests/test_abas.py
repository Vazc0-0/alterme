import pytest
from fastapi.testclient import TestClient

from alterme.agentes.abas.modelos import AcaoAba, InterpretacaoAbas
from alterme.api.dependencias import obter_nucleo
from alterme.api.main import app
from alterme.config import Settings, get_settings
from alterme.nucleo.modelos import LIMITE_ABAS, MensagemEntrada, NovaAba
from alterme.orquestrador.roteador import Roteamento
from tests.conftest import AGORA, roteamento

TOKEN = "token-de-teste"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


def _msg(texto: str) -> MensagemEntrada:
    return MensagemEntrada(canal="app", usuario_id="eu", texto=texto, recebida_em=AGORA)


def _nucleo_abas(montar_nucleo, *acoes: AcaoAba, mensagem="Feito!"):
    nucleo, modelo, _ = montar_nucleo(rota=roteamento(("abas", "x")))
    modelo.respostas[InterpretacaoAbas] = InterpretacaoAbas(acoes=list(acoes), mensagem=mensagem)
    return nucleo, modelo


async def test_chat_adiciona_marca_e_remove_itens(montar_nucleo):
    nucleo, modelo = _nucleo_abas(
        montar_nucleo, AcaoAba(tipo="adicionar", aba="lista de COMPRAS", itens=["Leite", "Pão"])
    )
    aba = nucleo.criar_aba(NovaAba(nome="Lista de compras", icone="carrinho"))

    resposta = await nucleo.processar(_msg("coloca leite e pão na lista de compras"))
    assert resposta.abas_alteradas == [aba.id]
    assert [i.texto for i in nucleo.aba(aba.id).itens] == ["Leite", "Pão"]
    assert nucleo.listar_abas()[0].abertos == 2
    # o roteador recebe o nome das abas existentes
    assert "Lista de compras" in modelo.chamadas_de(Roteamento)[0]["instrucoes"]

    modelo.respostas[InterpretacaoAbas] = InterpretacaoAbas(
        acoes=[
            AcaoAba(tipo="marcar", aba="lista de compras", itens=["leite"]),
            AcaoAba(tipo="remover", aba="lista de compras", itens=["pao"]),
        ],
        mensagem="Ok",
    )
    await nucleo.processar(_msg("comprei leite, tira o pão"))
    itens = nucleo.aba(aba.id).itens
    assert [(i.texto, i.feito) for i in itens] == [("Leite", True)]


async def test_aba_inexistente_nao_e_criada_sem_pedido(montar_nucleo):
    nucleo, _ = _nucleo_abas(montar_nucleo, AcaoAba(tipo="adicionar", aba="Filmes", itens=["Duna"]))
    nucleo.criar_aba(NovaAba(nome="Futebol", tipo="notas"))
    resposta = await nucleo.processar(_msg("anota Duna em filmes"))
    assert "Não achei a aba “Filmes”" in resposta.texto
    assert [a.nome for a in nucleo.listar_abas()] == ["Futebol"]


async def test_chat_cria_aba_quando_pedido(montar_nucleo):
    nucleo, _ = _nucleo_abas(
        montar_nucleo,
        AcaoAba(tipo="criar_aba", aba="Futebol", tipo_aba="notas"),
        AcaoAba(tipo="adicionar", aba="Futebol", itens=["Jogo sábado 16h"]),
    )
    resposta = await nucleo.processar(_msg("cria uma aba de futebol e anota o jogo de sábado"))
    abas = nucleo.listar_abas()
    assert [(a.nome, a.tipo) for a in abas] == [("Futebol", "notas")]
    assert nucleo.aba(abas[0].id).itens[0].texto == "Jogo sábado 16h"
    assert resposta.abas_alteradas == [abas[0].id]


def test_limites_e_nomes_repetidos(montar_nucleo):
    from alterme.nucleo.processador import ErroProposta

    nucleo, _, _ = montar_nucleo()
    nucleo.criar_aba(NovaAba(nome="Compras"))
    with pytest.raises(ErroProposta, match="Já existe"):
        nucleo.criar_aba(NovaAba(nome="cómpras "))
    for i in range(LIMITE_ABAS - 1):
        nucleo.criar_aba(NovaAba(nome=f"Aba {i}"))
    with pytest.raises(ErroProposta) as erro:
        nucleo.criar_aba(NovaAba(nome="Mais uma"))
    assert erro.value.status == 409


@pytest.fixture
def cliente(montar_nucleo):
    nucleo, _, _ = montar_nucleo()
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, api_token=TOKEN)
    app.dependency_overrides[obter_nucleo] = lambda: nucleo
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def test_api_crud_de_abas_e_itens(cliente):
    assert cliente.get("/v1/abas").status_code == 401
    criada = cliente.post(
        "/v1/abas", json={"nome": "Compras", "icone": "carrinho", "cor": "lima"}, headers=AUTH
    )
    assert criada.status_code == 201
    aba_id = criada.json()["id"]
    assert cliente.post("/v1/abas", json={"nome": "compras"}, headers=AUTH).status_code == 409
    assert (
        cliente.post("/v1/abas", json={"nome": "X", "icone": "nave"}, headers=AUTH).status_code
        == 422
    )

    item = cliente.post(f"/v1/abas/{aba_id}/itens", json={"texto": "Arroz"}, headers=AUTH).json()
    cliente.post(f"/v1/abas/{aba_id}/itens", json={"texto": "Feijão"}, headers=AUTH)
    marcado = cliente.patch(
        f"/v1/abas/{aba_id}/itens/{item['id']}", json={"feito": True}, headers=AUTH
    )
    assert marcado.json()["feito"] is True
    assert cliente.get("/v1/abas", headers=AUTH).json()[0]["abertos"] == 1

    limpa = cliente.post(f"/v1/abas/{aba_id}/limpar", headers=AUTH).json()
    assert [i["texto"] for i in limpa["itens"]] == ["Feijão"]

    renomeada = cliente.patch(f"/v1/abas/{aba_id}", json={"nome": "Mercado"}, headers=AUTH)
    assert renomeada.json()["nome"] == "Mercado"
    assert cliente.delete(f"/v1/abas/{aba_id}/itens/999", headers=AUTH).status_code == 404
    assert cliente.delete(f"/v1/abas/{aba_id}", headers=AUTH).status_code == 204
    assert cliente.get(f"/v1/abas/{aba_id}", headers=AUTH).status_code == 404


def test_cors_libera_patch_e_delete(cliente):
    for metodo in ("PATCH", "DELETE"):
        r = cliente.options(
            "/v1/abas/1",
            headers={
                "Origin": "http://localhost:8081",
                "Access-Control-Request-Method": metodo,
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        assert r.status_code == 200
