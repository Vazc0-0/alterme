from alterme.validacao import validar_eventos
from tests.conftest import AGORA, FUSO, evento, existente


def _validar(*eventos, existentes=()):
    return validar_eventos(list(eventos), agora=AGORA, existentes=list(existentes), fuso=FUSO)


def test_evento_valido_sem_avisos():
    r = _validar(evento())
    assert r.erros == []
    assert r.eventos[0].avisos == []


def test_horario_invalido():
    r = _validar(evento(inicio="amanhã de manhã"))
    assert r.eventos == []
    assert "horário" in r.erros[0]


def test_duracao_zero_ou_longa_demais():
    assert _validar(evento(duracao=0)).erros
    assert _validar(evento(duracao=13 * 60)).erros


def test_passado_com_tolerancia_de_5_minutos():
    assert _validar(evento(inicio="2026-11-27T08:57")).erros == []
    assert _validar(evento(inicio="2026-11-27T08:00")).erros


def test_encostar_no_fim_de_outro_nao_e_conflito():
    r = _validar(evento(), existentes=[existente("Antes", "2026-11-28T09:00", "2026-11-28T10:00")])
    assert r.eventos[0].avisos == []


def test_conflito_dentro_da_mesma_proposta():
    r = _validar(evento("A", "2026-11-28T10:00"), evento("B", "2026-11-28T10:30"))
    assert "desta mesma proposta" in r.eventos[1].avisos[0]


def test_madrugada_gera_aviso():
    r = _validar(evento(inicio="2026-11-28T03:00"))
    assert "madrugada" in r.eventos[0].avisos[0]
