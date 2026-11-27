import { type Ref, useImperativeHandle, useRef, useState } from 'react';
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
  type Avatar,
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
import { IconePixel } from '../pixel/icones';
import { Mascote } from '../pixel/Mascote';
import { PixelBox } from '../pixel/PixelBox';
import { TextoPixel } from '../pixel/ui';
import { cores, fontes } from '../tema';

export type ControleChat = { enviarTexto: (texto: string) => void };

type Props = {
  config: ConfigApi;
  avatar: Avatar;
  aoMudar?: () => void;
  ref?: Ref<ControleChat>;
};

type Mensagem =
  | { id: string; tipo: 'texto'; autor: 'eu' | 'alterme' | 'erro'; texto: string; voz?: boolean }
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

export function TelaChat({ config, avatar, aoMudar, ref }: Props) {
  const [mensagens, setMensagens] = useState<Mensagem[]>([
    {
      id: 'boas-vindas',
      tipo: 'texto',
      autor: 'alterme',
      texto: 'Oi! Sou seu outro eu, a versão organizada. Me conta o que tem no seu dia.',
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

  useImperativeHandle(ref, () => ({ enviarTexto: (t: string) => enviar(t) }));

  async function enviar(pronto?: string) {
    const conteudo = (pronto ?? texto).trim();
    if (!conteudo || enviando) return;

    if (pronto === undefined) setTexto('');
    adicionar({ id: novoId(), tipo: 'texto', autor: 'eu', texto: conteudo });
    setEnviando(true);
    try {
      adicionar(...mensagensDaResposta(await enviarMensagem(config, conteudo)));
      aoMudar?.();
    } catch (e) {
      adicionar(erro(e));
    } finally {
      setEnviando(false);
    }
  }

  async function enviarVoz(uri: string) {
    // Balão provisório enquanto transcreve; depois vira o texto entendido
    const idBalao = novoId();
    adicionar({ id: idBalao, tipo: 'texto', autor: 'eu', texto: 'transcrevendo…', voz: true });
    setEnviando(true);
    try {
      const resposta = await enviarAudio(config, uri);
      const entendido = resposta.transcricao || '(não ouvi fala)';
      setMensagens((atuais) =>
        atuais.map((m) => (m.id === idBalao && m.tipo === 'texto' ? { ...m, texto: entendido } : m)),
      );
      adicionar(...mensagensDaResposta(resposta));
      aoMudar?.();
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
      <View style={estilos.topo}>
        <Mascote avatar={avatar} tamanho={40} />
        <View style={estilos.topoTextos}>
          <TextoPixel tamanho={11}>{avatar.nome.toUpperCase()}</TextoPixel>
          <Text style={estilos.online}>● online · 5 agentes</Text>
        </View>
      </View>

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
            <Balao autor={item.autor} texto={item.texto} voz={item.voz} />
          )
        }
      />

      {enviando && (
        <View style={estilos.digitando}>
          <ActivityIndicator size="small" color={cores.ciano} />
          <TextoPixel tamanho={8} cor={cores.textoSuave}>
            PENSANDO...
          </TextoPixel>
        </View>
      )}
      {gravando && (
        <View style={estilos.digitando}>
          <TextoPixel tamanho={8} cor={cores.erro}>
            ● GRAVANDO · TOQUE NO ■ PRA ENVIAR
          </TextoPixel>
        </View>
      )}

      <View style={estilos.barra}>
        <BotaoMicrofone
          desativado={enviando}
          aoGravar={enviarVoz}
          aoErro={(msg) => adicionar({ id: novoId(), tipo: 'texto', autor: 'erro', texto: msg })}
          aoMudarGravacao={setGravando}
        />
        <PixelBox cor={cores.cartao} style={estilos.entradaCaixa}>
          <TextInput
            editable={!gravando}
            style={estilos.entrada}
            value={texto}
            onChangeText={setTexto}
            placeholder="fala comigo…"
            placeholderTextColor={cores.textoSuave}
            multiline
            maxLength={4000}
          />
        </PixelBox>
        <Pressable
          onPress={() => enviar()}
          disabled={!texto.trim() || enviando}
          style={({ pressed }) => [
            (!texto.trim() || enviando) && estilos.desativado,
            pressed && estilos.pressionado,
          ]}
          accessibilityRole="button"
          accessibilityLabel="Enviar mensagem"
        >
          <PixelBox cor={cores.ciano} style={estilos.enviar}>
            <IconePixel nome="enviar" cor={cores.textoEscuro} tamanho={18} />
          </PixelBox>
        </Pressable>
      </View>
    </KeyboardAvoidingView>
  );
}

// Ondinha decorativa do balão de voz
const ONDA = [6, 12, 18, 10, 20, 14, 8, 16, 22, 12, 6, 14, 18, 10, 6];

function Balao({ autor, texto, voz }: { autor: 'eu' | 'alterme' | 'erro'; texto: string; voz?: boolean }) {
  if (autor === 'eu') {
    return (
      <PixelBox cor={cores.magenta} style={[estilos.balao, estilos.balaoMeu]}>
        {voz ? (
          <View style={estilos.onda}>
            <IconePixel nome="mic" cor={cores.textoEscuro} tamanho={14} />
            {ONDA.map((h, i) => (
              <View key={i} style={[estilos.ondaBarra, { height: h }]} />
            ))}
          </View>
        ) : null}
        <Text style={[estilos.balaoTexto, estilos.textoMeu, voz && estilos.textoVoz]}>{texto}</Text>
      </PixelBox>
    );
  }
  const erro = autor === 'erro';
  return (
    <PixelBox
      cor={erro ? cores.fundoErro : cores.cartao}
      borda={erro ? cores.erro : cores.hero}
      style={[estilos.balao, estilos.balaoDele]}
    >
      <Text style={[estilos.balaoTexto, erro && { color: cores.erro }]}>{texto}</Text>
    </PixelBox>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  topo: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 2,
    borderBottomColor: cores.hero,
  },
  topoTextos: { gap: 4 },
  online: { fontFamily: fontes.texto, fontSize: 12, color: cores.lima },
  lista: { padding: 16, gap: 10 },
  balao: { maxWidth: '84%', paddingHorizontal: 14, paddingVertical: 11, gap: 8 },
  balaoMeu: { alignSelf: 'flex-end' },
  balaoDele: { alignSelf: 'flex-start' },
  balaoTexto: { fontFamily: fontes.texto, fontSize: 15, lineHeight: 22, color: cores.texto },
  textoMeu: { color: cores.textoEscuro, fontFamily: fontes.textoMedio },
  textoVoz: { fontSize: 13, lineHeight: 19 },
  onda: { flexDirection: 'row', alignItems: 'center', gap: 3 },
  ondaBarra: { width: 3, backgroundColor: cores.textoEscuro },
  digitando: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 16, paddingBottom: 6 },
  barra: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    gap: 8,
    padding: 12,
    borderTopWidth: 2,
    borderTopColor: cores.hero,
    backgroundColor: cores.barra,
  },
  entradaCaixa: { flex: 1, minHeight: 48, justifyContent: 'center' },
  entrada: {
    maxHeight: 120,
    minHeight: 48,
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontFamily: fontes.texto,
    fontSize: 15,
    color: cores.texto,
  },
  enviar: { width: 48, height: 48, alignItems: 'center', justifyContent: 'center' },
  desativado: { opacity: 0.4 },
  pressionado: { opacity: 0.8 },
});
