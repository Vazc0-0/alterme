"""Núcleo do AlterMe: recebe mensagens, aciona o orquestrador e cuida das aprovações."""

import logging
from datetime import date, datetime, time, timedelta

from alterme.agentes.abas import AgenteAbas
from alterme.agentes.agenda import AgenteAgenda
from alterme.agentes.estudos import AgenteEstudos
from alterme.agentes.faculdade import NOMES_DIAS, AgenteFaculdade
from alterme.agentes.tarefas import AgenteTarefas
from alterme.ferramentas.calendario import Calendario, ErroCalendario, EventoExistente
from alterme.gamificacao import calcular_jogador
from alterme.llm import ErroLLM, ModeloEstruturado, Transcritor
from alterme.memoria import (
    RepositorioAbas,
    RepositorioEstudos,
    RepositorioFaculdade,
    RepositorioPerfil,
    RepositorioPropostas,
    RepositorioTarefas,
)
from alterme.nucleo.modelos import (
    LIMITE_ABAS,
    LIMITE_ITENS,
    Aba,
    AbaComItens,
    Avaliacao,
    Avatar,
    BlocoSugerido,
    EdicaoAba,
    EdicaoItem,
    EventoDoDia,
    EventoProposto,
    Faculdade,
    Hoje,
    ItemAba,
    Jogador,
    MensagemEntrada,
    NovaAba,
    PainelEstudos,
    Perfil,
    RespostaSaida,
    Tarefa,
    TarefaAfetada,
)
from alterme.orquestrador import ResultadoAgente, montar_grafo
from alterme.validacao import estudos as planejador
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
        estudos: RepositorioEstudos,
        fuso,
        relogio=None,
        transcritor: Transcritor | None = None,
        fim_semestre: date | None = None,
        janelas_estudo: str = planejador.JANELAS_PADRAO,
        perfil: RepositorioPerfil | None = None,
        abas: RepositorioAbas | None = None,
    ) -> None:
        self._perfil = perfil or RepositorioPerfil(tarefas._engine)
        self._abas = abas or RepositorioAbas(tarefas._engine)
        self._faculdade = faculdade
        self._estudos = estudos
        self._janelas_estudo = planejador.ler_janelas(janelas_estudo)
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
            self._agente_estudos = AgenteEstudos(modelo)
            self._agente_abas = AgenteAbas(modelo)
            self._grafo = montar_grafo(
                modelo=modelo,
                nomes_abas=lambda: [a.nome for a in self._abas.listar()],
                abas=self._executar_abas,
                agenda=self._executar_agenda,
                tarefas=self._executar_tarefas,
                faculdade=self._executar_faculdade,
                estudos=self._executar_estudos,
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

    async def _executar_abas(self, trecho: str, agora: datetime) -> ResultadoAgente:
        base = ResultadoAgente(ordem=0, agente="abas")
        abas = [a for a in (self._abas.obter(x.id) for x in self._abas.listar()) if a]
        try:
            interpretacao = await self._agente_abas.interpretar(trecho, abas)
        except ErroLLM as erro:
            return base.model_copy(update={"texto": f"(Abas) Não consegui pensar agora: {erro}"})

        notas: list[str] = []
        alteradas: set[int] = set()
        for acao in interpretacao.acoes:
            if acao.tipo == "criar_aba":
                try:
                    nova = self.criar_aba(
                        NovaAba(nome=acao.aba.strip()[:20] or "Nova aba", tipo=acao.tipo_aba)
                    )
                except ErroProposta as erro:
                    notas.append(str(erro))
                    continue
                alteradas.add(nova.id)
                abas.append(AbaComItens(aba=nova, itens=[]))
                notas.append(f"Criei a aba “{nova.nome}”. Ela já aparece lá embaixo.")
                continue
            alvo = self._abas.por_nome(acao.aba)
            atual = next((a for a in abas if alvo and a.aba.id == alvo.id), None)
            if alvo is None or atual is None:
                nomes = ", ".join(f"“{a.aba.nome}”" for a in abas) or "nenhuma"
                notas.append(f"Não achei a aba “{acao.aba}”. Suas abas: {nomes}.")
                continue
            if acao.tipo == "adicionar":
                novos = [t.strip()[:500] for t in acao.itens if t.strip()]
                espaco = LIMITE_ITENS - self._abas.total_itens(alvo.id)
                for texto in novos[: max(0, espaco)]:
                    self._abas.adicionar(alvo.id, texto)
                if len(novos) > espaco:
                    notas.append(f"A aba “{alvo.nome}” chegou no limite de {LIMITE_ITENS} itens.")
                if novos and espaco > 0:
                    alteradas.add(alvo.id)
            elif acao.tipo in ("marcar", "remover"):
                for citado in acao.itens:
                    item = _achar_item(atual.itens, citado)
                    if item is None:
                        notas.append(f"Não achei “{citado}” em “{alvo.nome}”.")
                    elif acao.tipo == "marcar":
                        self._abas.editar_item(alvo.id, item.id, texto=None, feito=True)
                        alteradas.add(alvo.id)
                    else:
                        self._abas.apagar_item(alvo.id, item.id)
                        alteradas.add(alvo.id)
            elif acao.tipo == "listar":
                abertos = [i.texto for i in atual.itens if not i.feito]
                notas.append(
                    f"{alvo.nome}: " + ("; ".join(abertos) if abertos else "nada em aberto.")
                )

        texto = "\n".join(p for p in [interpretacao.mensagem, *notas] if p)
        return base.model_copy(update={"texto": texto, "abas": sorted(alteradas)})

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

    async def _executar_estudos(self, trecho: str, agora: datetime) -> ResultadoAgente:
        base = ResultadoAgente(ordem=0, agente="estudos")
        hoje = agora.date()
        progresso = self._estudos.progresso_da_semana(hoje)
        try:
            interpretacao = await self._agente_estudos.interpretar(trecho, agora, progresso)
        except ErroLLM as erro:
            return base.model_copy(update={"texto": f"(Estudos) Não consegui pensar agora: {erro}"})

        notas: list[str] = []
        proposta = None
        ids = {p.meta.id for p in progresso}
        por_titulo = {p.meta.titulo.lower(): p.meta for p in progresso}
        for acao in interpretacao.acoes:
            if acao.tipo == "criar_meta" and acao.titulo:
                titulo = acao.titulo.strip()
                horas = min(max(acao.horas_semana or 3, 0.5), 40)
                existente = por_titulo.get(titulo.lower())
                if existente:
                    self._estudos.atualizar_meta(
                        existente.id, horas_semana=acao.horas_semana, prazo=_ler_data(acao.prazo)
                    )
                    notas.append(f"Atualizei a meta {titulo}.")
                    continue
                meta = self._estudos.criar_meta(
                    titulo=titulo, horas_semana=horas, prazo=_ler_data(acao.prazo)
                )
                ids.add(meta.id)
                por_titulo[titulo.lower()] = meta
                notas.append(f"Meta criada: {titulo}, {horas:g}h por semana.")
            elif acao.tipo == "registrar_sessao":
                minutos = acao.minutos or 0
                if acao.meta_id not in ids or not (0 < minutos <= 12 * 60):
                    notas.append("Não consegui registrar esse estudo (meta ou tempo não bateu).")
                    continue
                self._estudos.registrar_sessao(meta_id=acao.meta_id, data=hoje, minutos=minutos)
                notas.append(f"Registrei {_horas(minutos)} de estudo. 💪")
            elif acao.tipo == "planejar" and proposta is None:
                dias = min(max(acao.dias or 7, 1), 14)
                blocos, aviso = await self._planejar_estudos(agora, dias)
                if aviso:
                    notas.append(aviso)
                if blocos:
                    proposta = self._propostas.criar(blocos)
                    notas.append("Encaixei os blocos nos seus horários livres. Confere e aprova:")
                elif not aviso:
                    notas.append(
                        "Não sobrou horário livre (ou as metas da semana já estão cumpridas)."
                    )
            elif acao.tipo == "progresso":
                notas.append(_resumo_estudos(self._estudos.progresso_da_semana(hoje)))

        texto = "\n".join(p for p in [interpretacao.mensagem, *notas] if p)
        return base.model_copy(update={"texto": texto, "proposta": proposta})

    async def _planejar_estudos(self, agora: datetime, dias: int):
        """Monta os blocos: ocupado = agenda do Google + aulas da grade."""
        inicio = agora
        fim = agora + timedelta(days=dias)
        ocupados: list[planejador.Intervalo] = []
        aviso = None
        if self._calendario is not None:
            try:
                for e in await self._calendario.listar_eventos(inicio, fim):
                    ocupados.append(planejador.Intervalo(e.inicio, e.fim))
            except ErroCalendario as erro:
                aviso = f"Não consegui ler sua agenda ({erro}); considerei só as aulas."
        for d in range(dias + 1):
            dia = agora.date() + timedelta(days=d)
            for aula in self._faculdade.aulas(dia_semana=dia.weekday()):
                ocupados.append(
                    planejador.Intervalo(
                        datetime.combine(dia, time.fromisoformat(aula.inicio), tzinfo=self._fuso),
                        datetime.combine(dia, time.fromisoformat(aula.fim), tzinfo=self._fuso),
                    )
                )
        if not self._estudos.metas_ativas():
            return [], "Você ainda não tem metas de estudo. Me fala tipo “AZ-900, 4h por semana”."
        blocos = planejador.planejar_blocos(
            progresso=self._estudos.progresso_da_semana(agora.date()),
            ocupados=ocupados,
            agora=agora,
            dias=dias,
            janelas=self._janelas_estudo,
        )
        return blocos, aviso

    def faculdade(self) -> Faculdade:
        hoje = self._relogio().date()
        return Faculdade(
            aulas=self._faculdade.aulas(),
            avaliacoes=self._com_missao(self._faculdade.proximas_avaliacoes(hoje, dias=120)),
        )

    def _com_missao(self, avaliacoes: list[Avaliacao]) -> list[Avaliacao]:
        """Marca se a tarefa de preparação ligada à avaliação já foi concluída."""
        saida = []
        for av in avaliacoes:
            tarefa = self._tarefas.obter(av.tarefa_id) if av.tarefa_id else None
            concluida = None if tarefa is None else tarefa.status == "concluida"
            saida.append(av.model_copy(update={"missao_concluida": concluida}))
        return saida

    # ── Abas do usuário ──────────────────────────────────────────────────────

    def listar_abas(self) -> list[Aba]:
        return self._abas.listar()

    def criar_aba(self, nova: NovaAba) -> Aba:
        if self._abas.contar() >= LIMITE_ABAS:
            raise ErroProposta(f"Dá pra ter até {LIMITE_ABAS} abas. Apague uma antes.", 409)
        if self._abas.por_nome(nova.nome):
            raise ErroProposta(f"Já existe uma aba chamada “{nova.nome.strip()}”.", 409)
        return self._abas.criar(nova)

    def editar_aba(self, aba_id: int, edicao: EdicaoAba) -> Aba:
        if edicao.nome:
            outra = self._abas.por_nome(edicao.nome)
            if outra and outra.id != aba_id:
                raise ErroProposta(f"Já existe uma aba chamada “{edicao.nome.strip()}”.", 409)
        aba = self._abas.editar(aba_id, edicao)
        if aba is None:
            raise ErroProposta("Aba não encontrada.", 404)
        return aba

    def apagar_aba(self, aba_id: int) -> None:
        if not self._abas.apagar(aba_id):
            raise ErroProposta("Aba não encontrada.", 404)

    def aba(self, aba_id: int) -> AbaComItens:
        aba = self._abas.obter(aba_id)
        if aba is None:
            raise ErroProposta("Aba não encontrada.", 404)
        return aba

    def adicionar_item(self, aba_id: int, texto: str) -> ItemAba:
        self.aba(aba_id)
        if self._abas.total_itens(aba_id) >= LIMITE_ITENS:
            raise ErroProposta(f"Essa aba chegou no limite de {LIMITE_ITENS} itens.", 409)
        return self._abas.adicionar(aba_id, texto)

    def editar_item(self, aba_id: int, item_id: int, edicao: EdicaoItem) -> ItemAba:
        item = self._abas.editar_item(aba_id, item_id, texto=edicao.texto, feito=edicao.feito)
        if item is None:
            raise ErroProposta("Item não encontrado.", 404)
        return item

    def apagar_item(self, aba_id: int, item_id: int) -> None:
        if not self._abas.apagar_item(aba_id, item_id):
            raise ErroProposta("Item não encontrado.", 404)

    def limpar_feitos(self, aba_id: int) -> AbaComItens:
        self.aba(aba_id)
        self._abas.limpar_feitos(aba_id)
        return self.aba(aba_id)

    # ── Personagem e gamificação ─────────────────────────────────────────────

    def jogador(self) -> Jogador:
        hoje = self._relogio().date()
        return calcular_jogador(
            minutos=self._estudos.minutos_totais(),
            tarefas_concluidas=self._tarefas.total_concluidas(),
            dias_com_estudo=self._estudos.dias_com_estudo(hoje - timedelta(days=400)),
            hoje=hoje,
        )

    def perfil(self) -> Perfil:
        return Perfil(avatar=self._perfil.avatar(), jogador=self.jogador())

    def salvar_avatar(self, avatar: Avatar) -> Perfil:
        self._perfil.salvar_avatar(avatar)
        return self.perfil()

    async def painel_estudos(self) -> PainelEstudos:
        """Progresso + XP + sugestão de blocos. Não cria proposta: só mostra."""
        agora = self._relogio()
        sugestoes: list[BlocoSugerido] = []
        aviso = None
        if self._estudos.metas_ativas():
            blocos, aviso = await self._planejar_estudos(agora, 7)
            sugestoes = [
                BlocoSugerido(titulo=b.titulo, inicio=b.inicio, fim=b.fim) for b in blocos[:6]
            ]
        return PainelEstudos(
            progresso=self._estudos.progresso_da_semana(agora.date()),
            jogador=self.jogador(),
            sugestoes=sugestoes,
            aviso=aviso,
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
        hoje = Hoje(
            data=agora.date(),
            eventos=eventos,
            tarefas=self._tarefas.pendentes(),
            aulas=self._faculdade.aulas(dia_semana=agora.weekday()),
            avaliacoes=self._com_missao(self._faculdade.proximas_avaliacoes(agora.date(), dias=14)),
            estudos=self._estudos.progresso_da_semana(agora.date()),
            aviso=aviso,
            jogador=self.jogador(),
        )
        hoje.resumo = montar_resumo(hoje, agora)
        return hoje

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


def _achar_item(itens: list[ItemAba], citado: str) -> ItemAba | None:
    """Acha o item pelo texto, ignorando acento e maiúscula; prefere os em aberto."""
    from alterme.memoria.repositorios import normalizar_nome

    alvo = normalizar_nome(citado)
    ordenados = sorted(itens, key=lambda i: i.feito)
    exato = next((i for i in ordenados if normalizar_nome(i.texto) == alvo), None)
    return exato or next((i for i in ordenados if alvo and alvo in normalizar_nome(i.texto)), None)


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


def _horas(minutos: int) -> str:
    return f"{minutos // 60}h{minutos % 60:02d}"


def _resumo_estudos(progresso) -> str:
    if not progresso:
        return "Nenhuma meta de estudo ainda."
    linhas = ["Estudos desta semana:"]
    for p in progresso:
        feito, alvo = p.minutos_semana, p.minutos_alvo
        marca = " ✅" if feito >= alvo else ""
        linhas.append(f"• {p.meta.titulo}: {_horas(feito)} de {_horas(alvo)}{marca}")
    return "\n".join(linhas)


def montar_resumo(hoje, agora: datetime) -> str:
    """Resumo do dia em uma frase, sem IA (não gasta cota e nunca inventa)."""
    hora = agora.hour
    saudacao = "Bom dia" if hora < 12 else "Boa tarde" if hora < 18 else "Boa noite"
    partes: list[str] = []

    futuros = [e for e in hoje.eventos if e.fim > agora]
    if futuros:
        prox = futuros[0]
        partes.append(
            f"{len(futuros)} compromisso{'s' if len(futuros) > 1 else ''} pela frente "
            f"(próximo: {prox.titulo} às {prox.inicio:%H:%M})"
        )
    if hoje.aulas:
        partes.append("aula de " + ", ".join(f"{a.disciplina} às {a.inicio}" for a in hoje.aulas))

    atrasadas = [t for t in hoje.tarefas if t.prazo and t.prazo < hoje.data]
    para_hoje = [t for t in hoje.tarefas if t.prazo == hoje.data]
    if atrasadas:
        plural = "s" if len(atrasadas) > 1 else ""
        partes.append(f"{len(atrasadas)} tarefa{plural} atrasada{plural}")
    if para_hoje:
        partes.append(f"{len(para_hoje)} pra hoje")

    perto = [a for a in hoje.avaliacoes if (a.data - hoje.data).days <= 3]
    for av in perto[:2]:
        dias = (av.data - hoje.data).days
        quando = "hoje" if dias == 0 else "amanhã" if dias == 1 else f"em {dias} dias"
        partes.append(f"{av.tipo} de {av.disciplina} {quando}")

    for p in hoje.estudos:
        if p.minutos_semana < p.minutos_alvo:
            falta = p.minutos_alvo - p.minutos_semana
            partes.append(f"faltam {_horas(falta)} de {p.meta.titulo} na semana")
            break

    if not partes:
        return f"{saudacao}! Dia livre por aqui. Que tal adiantar algum estudo? 😉"
    return f"{saudacao}! Hoje: " + "; ".join(partes) + "."
