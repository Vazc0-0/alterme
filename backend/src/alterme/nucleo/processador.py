"""Núcleo do AlterMe: recebe mensagens, aciona o orquestrador e cuida das aprovações."""

import logging
from datetime import date, datetime, time, timedelta

from alterme.agentes.agenda import AgenteAgenda
from alterme.agentes.faculdade import NOMES_DIAS, AgenteFaculdade
from alterme.agentes.tarefas import AgenteTarefas
from alterme.ferramentas.calendario import Calendario, ErroCalendario, EventoExistente
from alterme.llm import ErroLLM, ModeloEstruturado, Transcritor
from alterme.memoria import RepositorioFaculdade, RepositorioPropostas, RepositorioTarefas
from alterme.nucleo.modelos import (
    EventoDoDia,
    EventoProposto,
    Faculdade,
    Hoje,
    MensagemEntrada,
    RespostaSaida,
    Tarefa,
    TarefaAfetada,
)
from alterme.orquestrador import ResultadoAgente, montar_grafo
from alterme.validacao import faculdade as regras_faculdade
from alterme.validacao import validar_eventos

logger = logging.getLogger(__name__)

BOAS_VINDAS = (
    "Oi! Eu sou o AlterMe, sua versão organizada. 🗓️\n"
    "Me fala compromissos (“reunião amanhã às 10h”) ou tarefas "
    "(“entregar o trabalho de ED sexta”) que eu organizo tudo."
)
SAUDACOES = {"oi", "olá", "ola", "ajuda", "bom dia", "boa tarde", "boa noite"}


class ErroProposta(Exception):
    def __init__(self, mensagem: str, status: int) -> None:
        super().__init__(mensagem)
        self.status = status


class Nucleo:
    def __init__(
        self,
        *,
        modelo: ModeloEstruturado | None,
        calendario: Calendario | None,
        propostas: RepositorioPropostas,
        tarefas: RepositorioTarefas,
        faculdade: RepositorioFaculdade,
        fuso,
        relogio=None,
        transcritor: Transcritor | None = None,
        fim_semestre: date | None = None,
    ) -> None:
        self._faculdade = faculdade
        self._fim_semestre = fim_semestre
        self._transcritor = transcritor
        self._calendario = calendario
        self._propostas = propostas
        self._tarefas = tarefas
        self._fuso = fuso
        self._relogio = relogio or (lambda: datetime.now(fuso))
        self._grafo = None
        if modelo is not None:
            self._agente_agenda = AgenteAgenda(modelo)
            self._agente_tarefas = AgenteTarefas(modelo)
            self._agente_faculdade = AgenteFaculdade(modelo)
            self._grafo = montar_grafo(
                modelo=modelo,
                agenda=self._executar_agenda,
                tarefas=self._executar_tarefas,
                faculdade=self._executar_faculdade,
            )

    # ── Mensagens ────────────────────────────────────────────────────────────

    async def processar(self, mensagem: MensagemEntrada) -> RespostaSaida:
        texto = mensagem.texto.strip()
        if not texto:
            return RespostaSaida(texto="Não entendi. Pode mandar de novo?")
        if texto.lower().strip("!?.") in SAUDACOES:
            return RespostaSaida(texto=BOAS_VINDAS)
        if self._grafo is None:
            return RespostaSaida(
                texto="Ainda não tenho um modelo de IA configurado (falta a GEMINI_API_KEY)."
            )
        try:
            estado = await self._grafo.ainvoke({"texto": texto, "agora": self._relogio()})
        except ErroLLM as erro:
            return RespostaSaida(texto=f"Tive um problema pra pensar agora: {erro}")
        return estado["resposta"]

    async def processar_audio(
        self, *, audio: bytes, mime_type: str, usuario_id: str, recebida_em: datetime
    ) -> RespostaSaida:
        """Transcreve a mensagem de voz e segue o mesmo caminho de uma mensagem de texto."""
        if self._transcritor is None:
            return RespostaSaida(texto="Ainda não consigo ouvir áudio (falta a GEMINI_API_KEY).")
        try:
            texto = await self._transcritor.transcrever(audio=audio, mime_type=mime_type)
        except ErroLLM as erro:
            return RespostaSaida(texto=f"Não consegui entender o áudio: {erro}")
        if not texto:
            return RespostaSaida(
                texto="Não ouvi nada no áudio. Pode gravar de novo?", transcricao=""
            )
        resposta = await self.processar(
            MensagemEntrada(
                canal="app-audio", usuario_id=usuario_id, texto=texto, recebida_em=recebida_em
            )
        )
        return resposta.model_copy(update={"transcricao": texto})

    async def _executar_agenda(self, trecho: str, agora: datetime) -> ResultadoAgente:
        base = ResultadoAgente(ordem=0, agente="agenda")
        try:
            interpretacao = await self._agente_agenda.interpretar(trecho, agora)
        except ErroLLM as erro:
            return base.model_copy(update={"texto": f"(Agenda) Não consegui pensar agora: {erro}"})

        if not interpretacao.sobre_agenda or not interpretacao.eventos:
            return base.model_copy(update={"texto": interpretacao.mensagem})

        existentes, aviso = await self._eventos_existentes(interpretacao.eventos)
        resultado = validar_eventos(
            interpretacao.eventos, agora=agora, existentes=existentes, fuso=self._fuso
        )
        partes = [interpretacao.mensagem] if interpretacao.mensagem else []
        partes += resultado.erros
        if not resultado.eventos:
            return base.model_copy(
                update={"texto": "\n".join(partes) or "Não consegui montar esse evento."}
            )
        if aviso:
            for evento in resultado.eventos:
                evento.avisos.append(aviso)
        proposta = self._propostas.criar(resultado.eventos)
        partes.append("Confere e aprova pra eu colocar na sua agenda:")
        return base.model_copy(update={"texto": "\n".join(partes), "proposta": proposta})

    async def _executar_tarefas(self, trecho: str, agora: datetime) -> ResultadoAgente:
        base = ResultadoAgente(ordem=0, agente="tarefas")
        pendentes = self._tarefas.pendentes()
        try:
            interpretacao = await self._agente_tarefas.interpretar(trecho, agora, pendentes)
        except ErroLLM as erro:
            return base.model_copy(update={"texto": f"(Tarefas) Não consegui pensar agora: {erro}"})

        afetadas: list[TarefaAfetada] = []
        avisos: list[str] = []
        ids_pendentes = {t.id for t in pendentes}
        for acao in interpretacao.acoes:
            if acao.tipo == "criar" and acao.titulo:
                prazo = _ler_data(acao.prazo)
                if acao.prazo and prazo is None:
                    avisos.append(f"Não entendi o prazo de “{acao.titulo}”; criei sem prazo.")
                elif prazo and prazo < agora.date():
                    avisos.append(f"O prazo de “{acao.titulo}” já passou ({prazo:%d/%m}).")
                tarefa = self._tarefas.criar(
                    titulo=acao.titulo.strip(),
                    categoria=acao.categoria,
                    prazo=prazo,
                    prioridade=acao.prioridade,
                )
                afetadas.append(TarefaAfetada(acao="criada", tarefa=tarefa))
            elif acao.tipo == "concluir":
                if acao.tarefa_id not in ids_pendentes:
                    avisos.append("Não achei essa tarefa entre as pendentes.")
                    continue
                tarefa = self._tarefas.concluir(acao.tarefa_id)
                if tarefa:
                    afetadas.append(TarefaAfetada(acao="concluida", tarefa=tarefa))
            elif acao.tipo == "listar":
                avisos.append(_resumo_pendentes(pendentes, agora.date()))

        texto = "\n".join([interpretacao.mensagem, *avisos]).strip()
        return base.model_copy(update={"texto": texto, "tarefas": afetadas})

    async def _executar_faculdade(self, trecho: str, agora: datetime) -> ResultadoAgente:
        base = ResultadoAgente(ordem=0, agente="faculdade")
        aulas = self._faculdade.aulas()
        try:
            interpretacao = await self._agente_faculdade.interpretar(trecho, agora, aulas)
        except ErroLLM as erro:
            return base.model_copy(
                update={"texto": f"(Faculdade) Não consegui pensar agora: {erro}"}
            )

        hoje = agora.date()
        ate = regras_faculdade.fim_do_semestre(hoje, self._fim_semestre)
        eventos: list[EventoProposto] = []
        afetadas: list[TarefaAfetada] = []
        notas: list[str] = []

        for acao in interpretacao.acoes:
            disciplina = (acao.disciplina or "").strip()
            if acao.tipo == "cadastrar_aula":
                dia = regras_faculdade.DIAS.get((acao.dia_semana or "").lower())
                inicio = regras_faculdade.ler_hora(acao.inicio)
                fim = regras_faculdade.ler_hora(acao.fim)
                if inicio and not fim:
                    fim = (datetime.combine(hoje, inicio) + timedelta(minutes=100)).time()
                if not disciplina or dia is None or not inicio or not fim or fim <= inicio:
                    notas.append(
                        f"Faltou dia ou horário válido para a aula de {disciplina or '?'}."
                    )
                    continue
                hhmm = inicio.strftime("%H:%M")
                if self._faculdade.aula_existe(disciplina=disciplina, dia_semana=dia, inicio=hhmm):
                    notas.append(f"{disciplina} de {NOMES_DIAS[dia]} às {hhmm} já estava na grade.")
                    continue
                self._faculdade.criar_aula(
                    disciplina=disciplina,
                    dia_semana=dia,
                    inicio=hhmm,
                    fim=fim.strftime("%H:%M"),
                    local=acao.local,
                )
                eventos.append(
                    regras_faculdade.evento_de_aula(
                        disciplina=disciplina,
                        dia_semana=dia,
                        inicio=inicio,
                        fim=fim,
                        local=acao.local,
                        hoje=hoje,
                        ate=ate,
                        fuso=self._fuso,
                    )
                )
            elif acao.tipo == "registrar_avaliacao":
                data = _ler_data(acao.data)
                tipo = acao.avaliacao or "outro"
                if not disciplina or data is None:
                    notas.append("Faltou a disciplina ou a data da avaliação.")
                    continue
                if data < hoje:
                    notas.append(f"A data de {tipo} de {disciplina} ({data:%d/%m}) já passou.")
                    continue
                dias = (data - hoje).days
                tarefa = self._tarefas.criar(
                    titulo=regras_faculdade.titulo_da_tarefa(tipo, disciplina),
                    categoria="faculdade",
                    prazo=data,
                    prioridade="alta" if dias <= 7 else "media",
                )
                afetadas.append(TarefaAfetada(acao="criada", tarefa=tarefa))
                hora = regras_faculdade.ler_hora(acao.hora)
                self._faculdade.criar_avaliacao(
                    disciplina=disciplina,
                    tipo=tipo,
                    data=data,
                    hora=hora.strftime("%H:%M") if hora else None,
                    descricao=acao.descricao,
                    tarefa_id=tarefa.id,
                )
                if hora:
                    eventos.append(
                        regras_faculdade.evento_de_avaliacao(
                            disciplina=disciplina,
                            tipo=tipo,
                            data=data,
                            hora=hora,
                            local=acao.local,
                            fuso=self._fuso,
                        )
                    )
            elif acao.tipo == "listar":
                notas.append(
                    _resumo_faculdade(
                        self._faculdade.aulas(), self._faculdade.proximas_avaliacoes(hoje), hoje
                    )
                )

        partes = [interpretacao.mensagem, *notas]
        proposta = None
        if eventos:
            proposta = self._propostas.criar(eventos)
            partes.append("Confere e aprova pra eu colocar na sua agenda:")
        return base.model_copy(
            update={
                "texto": "\n".join(p for p in partes if p),
                "proposta": proposta,
                "tarefas": afetadas,
            }
        )

    def faculdade(self) -> Faculdade:
        hoje = self._relogio().date()
        return Faculdade(
            aulas=self._faculdade.aulas(),
            avaliacoes=self._faculdade.proximas_avaliacoes(hoje, dias=120),
        )

    # ── Propostas ────────────────────────────────────────────────────────────

    async def aprovar(self, proposta_id: str) -> RespostaSaida:
        proposta = self._proposta_pendente(proposta_id)
        if self._calendario is None:
            raise ErroProposta("Google Calendar não configurado.", 503)

        criados = []
        for evento in proposta.eventos:
            try:
                criados.append(await self._calendario.criar_evento(evento))
            except ErroCalendario as erro:
                if criados:
                    proposta.eventos = proposta.eventos[len(criados) :]
                    self._propostas.atualizar(proposta)
                    raise ErroProposta(
                        f"Criei {len(criados)} evento(s), mas parei no “{evento.titulo}”: {erro}",
                        502,
                    ) from erro
                raise ErroProposta(str(erro), 502) from erro

        proposta.status = "aprovada"
        self._propostas.atualizar(proposta)
        nomes = ", ".join(f"“{c.titulo}”" for c in criados)
        plural = "eventos" if len(criados) > 1 else "evento"
        return RespostaSaida(
            texto=f"Pronto! Coloquei {len(criados)} {plural} na agenda: {nomes}. ✅"
        )

    def recusar(self, proposta_id: str) -> RespostaSaida:
        proposta = self._proposta_pendente(proposta_id)
        proposta.status = "recusada"
        self._propostas.atualizar(proposta)
        return RespostaSaida(texto="Beleza, descartei. Se quiser, me fala de outro jeito.")

    def _proposta_pendente(self, proposta_id: str):
        proposta = self._propostas.obter(proposta_id)
        if proposta is None:
            raise ErroProposta("Proposta não encontrada ou expirada.", 404)
        if proposta.status != "pendente":
            raise ErroProposta(f"Essa proposta já foi {proposta.status}.", 409)
        return proposta

    # ── Tarefas e "Hoje" ─────────────────────────────────────────────────────

    def concluir_tarefa(self, tarefa_id: int) -> Tarefa:
        tarefa = self._tarefas.concluir(tarefa_id)
        if tarefa is None:
            raise ErroProposta("Tarefa não encontrada.", 404)
        return tarefa

    def tarefas_pendentes(self) -> list[Tarefa]:
        return self._tarefas.pendentes()

    async def hoje(self) -> Hoje:
        agora = self._relogio()
        inicio = datetime.combine(agora.date(), time.min, tzinfo=self._fuso)
        fim = inicio + timedelta(days=1)
        eventos: list[EventoDoDia] = []
        aviso = None
        if self._calendario is None:
            aviso = "Google Calendar não configurado."
        else:
            try:
                existentes = await self._calendario.listar_eventos(inicio, fim)
                eventos = [
                    EventoDoDia(titulo=e.titulo, inicio=e.inicio, fim=e.fim) for e in existentes
                ]
            except ErroCalendario as erro:
                aviso = str(erro)
        return Hoje(
            data=agora.date(),
            eventos=eventos,
            tarefas=self._tarefas.pendentes(),
            aulas=self._faculdade.aulas(dia_semana=agora.weekday()),
            avaliacoes=self._faculdade.proximas_avaliacoes(agora.date(), dias=14),
            aviso=aviso,
        )

    async def _eventos_existentes(self, extraidos) -> tuple[list[EventoExistente], str | None]:
        """Busca a agenda no intervalo dos eventos propostos para checar conflitos."""
        if self._calendario is None:
            return [], "Não consegui checar conflitos (Google Calendar não configurado)."
        datas = []
        for e in extraidos:
            try:
                datas.append(datetime.fromisoformat(e.inicio).replace(tzinfo=self._fuso))
            except ValueError:
                continue
        if not datas:
            return [], None
        inicio = min(datas) - timedelta(hours=1)
        fim = max(datas) + timedelta(hours=13)
        try:
            return await self._calendario.listar_eventos(inicio, fim), None
        except ErroCalendario as erro:
            logger.warning("Sem checagem de conflitos: %s", erro)
            return [], f"Não consegui checar conflitos: {erro}"


def _ler_data(valor: str | None) -> date | None:
    if not valor:
        return None
    try:
        return date.fromisoformat(valor[:10])
    except ValueError:
        return None


def _resumo_pendentes(pendentes: list[Tarefa], hoje: date) -> str:
    if not pendentes:
        return "Você não tem tarefas pendentes. 🎉"
    linhas = [f"Você tem {len(pendentes)} pendente(s):"]
    for t in pendentes[:10]:
        if t.prazo is None:
            quando = ""
        elif t.prazo < hoje:
            quando = f" (atrasada, era {t.prazo:%d/%m})"
        elif t.prazo == hoje:
            quando = " (hoje)"
        else:
            quando = f" (até {t.prazo:%d/%m})"
        linhas.append(f"• {t.titulo}{quando}")
    if len(pendentes) > 10:
        linhas.append(f"…e mais {len(pendentes) - 10}. Veja tudo na aba Hoje.")
    return "\n".join(linhas)


def _resumo_faculdade(aulas, avaliacoes, hoje: date) -> str:
    linhas = []
    if aulas:
        linhas.append("Sua grade:")
        linhas += [
            f"• {NOMES_DIAS[a.dia_semana]} {a.inicio}–{a.fim}: {a.disciplina}" for a in aulas
        ]
    else:
        linhas.append("Ainda não tem aula na grade. Me fala tipo “GA segunda 19h”.")
    if avaliacoes:
        linhas.append("Próximas avaliações:")
        for av in avaliacoes[:8]:
            dias = (av.data - hoje).days
            quando = "hoje" if dias == 0 else "amanhã" if dias == 1 else f"em {dias} dias"
            linhas.append(f"• {av.tipo} de {av.disciplina}: {av.data:%d/%m} ({quando})")
    return "\n".join(linhas)
