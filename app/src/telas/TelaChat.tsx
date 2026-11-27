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

import { enviarMensagem, ErroApi } from '../api';
import type { ConfigApi } from '../config';
import { cores } from '../tema';

type Mensagem = {
  id: string;
  autor: 'eu' | 'alterme' | 'erro';
  texto: string;
};

let contador = 0;
const novoId = () => `${Date.now()}-${contador++}`;

export function TelaChat({ config }: { config: ConfigApi }) {
  const [mensagens, setMensagens] = useState<Mensagem[]>([
    {
      id: 'boas-vindas',
      autor: 'alterme',
      texto: 'Oi, Gabriel! Me conta o que tem no seu dia que eu organizo. 🗓️',
    },
  ]);
  const [texto, setTexto] = useState('');
  const [enviando, setEnviando] = useState(false);
  const lista = useRef<FlatList<Mensagem>>(null);

  async function enviar() {
    const conteudo = texto.trim();
    if (!conteudo || enviando) return;

    setTexto('');
    setMensagens((atuais) => [...atuais, { id: novoId(), autor: 'eu', texto: conteudo }]);
    setEnviando(true);

    try {
      const resposta = await enviarMensagem(config, conteudo);
      setMensagens((atuais) => [
        ...atuais,
        { id: novoId(), autor: 'alterme', texto: resposta.texto },
      ]);
    } catch (erro) {
      const msg = erro instanceof ErroApi ? erro.message : 'Algo deu errado.';
      setMensagens((atuais) => [...atuais, { id: novoId(), autor: 'erro', texto: msg }]);
    } finally {
      setEnviando(false);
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
        renderItem={({ item }) => <Balao mensagem={item} />}
      />

      {enviando && (
        <View style={estilos.digitando}>
          <ActivityIndicator size="small" color={cores.textoSuave} />
          <Text style={estilos.digitandoTexto}>AlterMe está pensando…</Text>
        </View>
      )}

      <View style={estilos.barra}>
        <TextInput
          style={estilos.entrada}
          value={texto}
          onChangeText={setTexto}
          placeholder="Ex.: reunião amanhã às 10h"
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

function Balao({ mensagem }: { mensagem: Mensagem }) {
  const minha = mensagem.autor === 'eu';
  const erro = mensagem.autor === 'erro';
  return (
    <View
      style={[
        estilos.balao,
        minha ? estilos.balaoMeu : estilos.balaoDele,
        erro && estilos.balaoErro,
      ]}
    >
      <Text style={[estilos.balaoTexto, minha && estilos.balaoTextoMeu, erro && estilos.erroTexto]}>
        {mensagem.texto}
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
