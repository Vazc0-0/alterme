from datetime import UTC, datetime

import pytest

from alterme.agentes.agenda.modelos import InterpretacaoAgenda
from alterme.llm import ErroLLM
from alterme.nucleo import MensagemEntrada
from alterme.nucleo.processador import BOAS_VINDAS, ErroProposta
from tests.conftest import CalendarioFalso, evento, existente, interpretacao


def _msg(texto: str) -> MensagemEntrada:
    return MensagemEntrada(
        canal="teste", usuario_id="1", texto=texto, recebida_em=datetime.now(UTC)
    )


async def test_saudacao_nao_chama_o_modelo(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo()
    resposta = await nucleo.processar(_msg("Oi!"))
    assert resposta.texto == BOAS_VINDAS
    assert modelo.chamadas == []


async def test_texto_vazio(montar_nucleo):
    nucleo, _, _ = montar_nucleo()
    assert "Não entendi" in (await nucleo.processar(_msg("   "))).texto


async def test_sem_agente_configurado(montar_nucleo):
    nucleo, _, _ = montar_nucleo(com_agente=False)
    assert "GEMINI_API_KEY" in (await nucleo.processar(_msg("reunião amanhã"))).texto


async def test_agente_recebe_data_atual_nas_instrucoes(montar_nucleo):
    nucleo, modelo, _ = montar_nucleo(interpretacao(evento()))
    await nucleo.processar(_msg("reunião amanhã às 10h"))
    instrucoes = modelo.chamadas_de(InterpretacaoAgenda)[0]["instrucoes"]
    assert "2026-11-27 09:00 (sexta)" in instrucoes
    assert "- sexta = 2026-12-04" in instrucoes  # "sexta" dita numa sexta é a próxima


async def test_cria_proposta_com_dois_eventos(montar_nucleo):
    nucleo, _, _ = montar_nucleo(
        interpretacao(
            evento("Reunião A", "2026-11-28T10:00"), evento("Reunião B", "2026-11-28T15:00")
        )
    )
    resposta = await nucleo.processar(_msg("reuniões amanhã às 10h e às 15h"))
    assert resposta.proposta is not None
    assert [e.titulo for e in resposta.proposta.eventos] == ["Reunião A", "Reunião B"]
    assert resposta.proposta.eventos[0].inicio.isoformat() == "2026-11-28T10:00:00-03:00"
    assert resposta.proposta.eventos[0].fim.isoformat() == "2026-11-28T11:00:00-03:00"


async def test_mensagem_fora_de_agenda_nao_gera_proposta(montar_nucleo):
    nucleo, _, _ = montar_nucleo(interpretacao(mensagem="Tudo ótimo!", sobre_agenda=False))
    resposta = await nucleo.processar(_msg("tudo bem?"))
    assert resposta.texto == "Tudo ótimo!"
    assert resposta.proposta is None


async def test_falta_horario_pergunta(montar_nucleo):
    nucleo, _, _ = montar_nucleo(interpretacao(mensagem="Que horas é a reunião?"))
    resposta = await nucleo.processar(_msg("tenho reunião amanhã"))
    assert resposta.proposta is None
    assert "Que horas" in resposta.texto


async def test_erro_do_modelo_vira_mensagem_amigavel(montar_nucleo):
    nucleo, _, _ = montar_nucleo(ErroLLM("limite atingido"))
    resposta = await nucleo.processar(_msg("reunião amanhã às 10h"))
    assert "limite atingido" in resposta.texto


async def test_evento_no_passado_e_barrado(montar_nucleo):
    nucleo, _, _ = montar_nucleo(interpretacao(evento(inicio="2026-11-26T10:00")))
    resposta = await nucleo.processar(_msg("reunião ontem às 10h"))
    assert resposta.proposta is None
    assert "passado" in resposta.texto


async def test_conflito_vira_aviso(montar_nucleo):
    calendario = CalendarioFalso([existente("Aula de GA", "2026-11-28T10:30", "2026-11-28T12:00")])
    nucleo, _, _ = montar_nucleo(interpretacao(evento()), calendario)
    resposta = await nucleo.processar(_msg("reunião amanhã às 10h"))
    assert "Aula de GA" in resposta.proposta.eventos[0].avisos[0]


async def test_sem_acesso_ao_calendario_ainda_propoe(montar_nucleo):
    nucleo, _, _ = montar_nucleo(interpretacao(evento()), CalendarioFalso(falhar_listar=True))
    resposta = await nucleo.processar(_msg("reunião amanhã às 10h"))
    assert resposta.proposta is not None
    assert "conflitos" in resposta.proposta.eventos[0].avisos[0]


async def test_aprovar_cria_no_calendario(montar_nucleo):
    nucleo, _, calendario = montar_nucleo(interpretacao(evento()))
    proposta = (await nucleo.processar(_msg("reunião amanhã às 10h"))).proposta
    resposta = await nucleo.aprovar(proposta.id)
    assert "Pronto" in resposta.texto
    assert [e.titulo for e in calendario.criados] == ["Reunião"]


async def test_nao_aprova_duas_vezes(montar_nucleo):
    nucleo, _, calendario = montar_nucleo(interpretacao(evento()))
    proposta = (await nucleo.processar(_msg("reunião amanhã às 10h"))).proposta
    await nucleo.aprovar(proposta.id)
    with pytest.raises(ErroProposta) as erro:
        await nucleo.aprovar(proposta.id)
    assert erro.value.status == 409
    assert len(calendario.criados) == 1


async def test_falha_parcial_permite_tentar_so_o_que_faltou(montar_nucleo):
    calendario = CalendarioFalso(falhar_em="B")
    nucleo, _, _ = montar_nucleo(
        interpretacao(evento("A", "2026-11-28T10:00"), evento("B", "2026-11-28T15:00")), calendario
    )
    proposta = (await nucleo.processar(_msg("A às 10h e B às 15h"))).proposta
    with pytest.raises(ErroProposta) as erro:
        await nucleo.aprovar(proposta.id)
    assert erro.value.status == 502
    calendario.falhar_em = None
    await nucleo.aprovar(proposta.id)
    assert [e.titulo for e in calendario.criados] == ["A", "B"]


async def test_recusar_nao_cria_nada(montar_nucleo):
    nucleo, _, calendario = montar_nucleo(interpretacao(evento()))
    proposta = (await nucleo.processar(_msg("reunião amanhã às 10h"))).proposta
    assert "descartei" in nucleo.recusar(proposta.id).texto
    assert calendario.criados == []


async def test_proposta_inexistente(montar_nucleo):
    nucleo, _, _ = montar_nucleo()
    with pytest.raises(ErroProposta) as erro:
        nucleo.recusar("nao-existe")
    assert erro.value.status == 404
