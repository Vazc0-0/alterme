"""Ponto de entrada do núcleo.

Na v0.1 ele só responde de forma fixa. Na v0.3 esta função passa a chamar o
orquestrador (LangGraph), sem que nenhum canal precise mudar.
"""

from alterme.nucleo.modelos import MensagemEntrada, RespostaSaida

BOAS_VINDAS = (
    "Oi! Eu sou o AlterMe, sua versão organizada. 🗓️\n"
    "Por enquanto eu só repito o que você manda, mas logo vou cuidar da sua agenda, "
    "tarefas, faculdade e estudos."
)


async def processar_mensagem(mensagem: MensagemEntrada) -> RespostaSaida:
    texto = mensagem.texto.strip()

    if texto.lower() in {"oi", "olá", "ola", "ajuda"}:
        return RespostaSaida(texto=BOAS_VINDAS)

    if not texto:
        return RespostaSaida(texto="Não entendi. Pode mandar de novo?")

    return RespostaSaida(texto=f"Recebi: {texto}")
