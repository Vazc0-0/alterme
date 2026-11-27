import { useRef, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import {
  aprovarProposta,
  enviarAudio,
  enviarMensagem,
  ErroApi,
  type Proposta,
  recusarProposta,
  type RespostaAlterMe,
  type TarefaAfetada,
} from '../api';
import { CardProposta } from '../componentes/CardProposta';
import { BotaoMicrofone } from '../componentes/BotaoMicrofone';
import { CardTarefas } from '../componentes/CardTarefas';
import type { ConfigApi } from '../config';
import { cores } from '../tema';

type Mensagem =
  | { id: string; tipo: 'texto'; autor: 'eu' | 'alterme' | 'erro'; texto: string }
  | { id: string; tipo: 'proposta'; proposta: Proposta }
  | { id: string; tipo: 'tarefas'; itens: TarefaAfetada[] };

let contador = 0;
const novoId = () => `${Date.now()}-${contador++}`;

function mensagensDaResposta(resposta: RespostaAlterMe): Mensagem[] {
  const novas: Mensagem[] = [];
  if (resposta.texto) {
    novas.push({ id: novoId(), tipo: 'texto', autor: 'alterme', texto: resposta.texto });
  }
  if (resposta.tarefas?.length) {
    novas.push({ id: novoId(), tipo: 'tarefas', itens: resposta.tarefas });
  }
  const propostas = resposta.propostas?.length
    ? resposta.propostas
    : resposta.proposta
      ? [resposta.proposta]
      : [];
  for (const proposta of propostas) {
    novas.push({ id: novoId(), tipo: 'proposta', proposta });
  }
  return novas;
}

const erroParaTexto = (erro: unknown) => (erro instanceof ErroApi ? erro.message : 'Algo deu errado.');

export function TelaChat({ config }: { config: ConfigApi }) {
  const [mensagens, setMensagens] = useState<Mensagem[]>([
    {
      id: 'boas-vindas',
      tipo: 'texto',
      autor: 'alterme',
      texto: 'Oi, Gabriel! Me conta o que tem no seu dia que eu organizo. 🗓️',
    },
  ]);
  const [texto, setTexto] = useState('');
  const [enviando, setEnviando] = useState(false);
  const [gravando, setGravando] = useState(false);
  const [propostaOcupada, setPropostaOcupada] = useState<string | null>(null);
  const lista = useRef<FlatList<Mensagem>>(null);

  const adicionar = (...novas: Mensagem[]) => setMensagens((atuais) => [...atuais, ...novas]);
  const erro = (e: unknown): Mensagem => ({
    id: novoId(),
    tipo: 'texto',
    autor: 'erro',
    texto: erroParaTexto(e),
  });

  async function enviar() {
    const conteudo = texto.trim();
    if (!conteudo || enviando) return;

    setTexto('');
    adicionar({ id: novoId(), tipo: 'texto', autor: 'eu', texto: conteudo });
    setEnviando(true);
    try {
      adicionar(...mensagensDaResposta(await enviarMensagem(config, conteudo)));
    } catch (e) {
      adicionar(erro(e));
    } finally {
      setEnviando(false);
    }
  }

  async function enviarVoz(uri: string) {
    // Balão provisório enquanto transcreve; depois vira o texto entendido
    const idBalao = novoId();
    adicionar({ id: idBalao, tipo: 'texto', autor: 'eu', texto: '🎙️ Mensagem de voz…' });
    setEnviando(true);
    try {
      const resposta = await enviarAudio(config, uri);
      const entendido = resposta.transcricao ? `🎙️ ${resposta.transcricao}` : '🎙️ (sem fala)';
      setMensagens((atuais) =>
        atuais.map((m) => (m.id === idBalao && m.tipo === 'texto' ? { ...m, texto: entendido } : m)),
      );
      adicionar(...mensagensDaResposta(resposta));
    } catch (e) {
      adicionar(erro(e));
    } finally {
      setEnviando(false);
    }
  }

  async function decidir(proposta: Proposta, aprovar: boolean) {
    if (propostaOcupada) return;
    setPropostaOcupada(proposta.id);
    try {
      const resposta = aprovar
        ? await aprovarProposta(config, proposta.id)
        : await recusarProposta(config, proposta.id);
      const status = aprovar ? 'aprovada' : 'recusada';
      setMensagens((atuais) =>
        atuais.map((m) =>
          m.tipo === 'proposta' && m.proposta.id === proposta.id
            ? { ...m, proposta: { ...m.proposta, status } }
            : m,
        ),
      );
      adicionar(...mensagensDaResposta(resposta));
    } catch (e) {
      adicionar(erro(e));
    } finally {
      setPropostaOcupada(null);
    }
  }

  return (
    <KeyboardAvoidingView
      style={estilos.container}
      behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
    >
      <FlatList
        ref={lista}
        data={mensagens}
        keyExtractor={(m) => m.id}
        contentContainerStyle={estilos.lista}
        onContentSizeChange={() => lista.current?.scrollToEnd({ animated: true })}
        renderItem={({ item }) =>
          item.tipo === 'tarefas' ? (
            <CardTarefas itens={item.itens} />
          ) : item.tipo === 'proposta' ? (
            <CardProposta
              proposta={item.proposta}
              ocupado={propostaOcupada === item.proposta.id}
              aoAprovar={() => decidir(item.proposta, true)}
              aoRecusar={() => decidir(item.proposta, false)}
            />
          ) : (
            <Balao autor={item.autor} texto={item.texto} />
          )
        }
      />

      {enviando && (
        <View style={estilos.digitando}>
          <ActivityIndicator size="small" color={cores.textoSuave} />
          <Text style={estilos.digitandoTexto}>AlterMe está pensando…</Text>
        </View>
      )}
      {gravando && (
        <View style={estilos.digitando}>
          <Text style={estilos.gravandoTexto}>● Gravando… toque no ■ para enviar</Text>
        </View>
      )}

      <View style={estilos.barra}>
        <BotaoMicrofone
          desativado={enviando}
          aoGravar={enviarVoz}
          aoErro={(msg) => adicionar({ id: novoId(), tipo: 'texto', autor: 'erro', texto: msg })}
          aoMudarGravacao={setGravando}
        />
        <TextInput
          editable={!gravando}
          style={estilos.entrada}
          value={texto}
          onChangeText={setTexto}
          placeholder="Ex.: reunião amanhã às 10h e entregar o trabalho sexta"
          placeholderTextColor={cores.textoSuave}
          multiline
          maxLength={4000}
        />
        <Pressable
          onPress={enviar}
          disabled={!texto.trim() || enviando}
          style={({ pressed }) => [
            estilos.botao,
            (!texto.trim() || enviando) && estilos.botaoDesativado,
            pressed && estilos.botaoPressionado,
          ]}
          accessibilityRole="button"
          accessibilityLabel="Enviar mensagem"
        >
          <Text style={estilos.botaoTexto}>Enviar</Text>
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
}

function Balao({ autor, texto }: { autor: 'eu' | 'alterme' | 'erro'; texto: string }) {
  const minha = autor === 'eu';
  const erro = autor === 'erro';
  return (
    <View
      style={[estilos.balao, minha ? estilos.balaoMeu : estilos.balaoDele, erro && estilos.balaoErro]}
    >
      <Text style={[estilos.balaoTexto, minha && estilos.balaoTextoMeu, erro && estilos.erroTexto]}>
        {texto}
      </Text>
    </View>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  lista: { padding: 16, gap: 8 },
  balao: { maxWidth: '82%', paddingHorizontal: 14, paddingVertical: 10, borderRadius: 18 },
  balaoMeu: { alignSelf: 'flex-end', backgroundColor: cores.primaria, borderBottomRightRadius: 4 },
  balaoDele: {
    alignSelf: 'flex-start',
    backgroundColor: cores.superficie,
    borderBottomLeftRadius: 4,
    borderWidth: 1,
    borderColor: cores.borda,
  },
  balaoErro: { backgroundColor: cores.fundoErro, borderColor: cores.fundoErro },
  balaoTexto: { fontSize: 16, lineHeight: 22, color: cores.texto },
  balaoTextoMeu: { color: cores.textoPrimaria },
  erroTexto: { color: cores.erro },
  digitando: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 16 },
  digitandoTexto: { color: cores.textoSuave, fontSize: 14 },
  gravandoTexto: { color: cores.erro, fontSize: 14, fontWeight: '600' },
  barra: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    gap: 8,
    padding: 12,
    borderTopWidth: 1,
    borderTopColor: cores.borda,
    backgroundColor: cores.superficie,
  },
  entrada: {
    flex: 1,
    maxHeight: 120,
    minHeight: 44,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 22,
    backgroundColor: cores.fundo,
    fontSize: 16,
    color: cores.texto,
  },
  botao: {
    height: 44,
    paddingHorizontal: 18,
    borderRadius: 22,
    justifyContent: 'center',
    backgroundColor: cores.primaria,
  },
  botaoDesativado: { opacity: 0.4 },
  botaoPressionado: { opacity: 0.8 },
  botaoTexto: { color: cores.textoPrimaria, fontWeight: '600', fontSize: 16 },
});
