import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput } from 'react-native';

import { type ConfigApi, normalizarUrl, salvarConfig } from '../config';
import { cores } from '../tema';

type Props = {
  inicial: ConfigApi;
  aoSalvar: (config: ConfigApi) => void;
};

export function TelaConfig({ inicial, aoSalvar }: Props) {
  const [url, setUrl] = useState(inicial.url);
  const [token, setToken] = useState(inicial.token);
  const [salvando, setSalvando] = useState(false);
  const valido = url.trim().length > 0 && token.trim().length > 0;

  async function salvar() {
    if (!valido) return;
    setSalvando(true);
    const config = { url: normalizarUrl(url), token: token.trim() };
    await salvarConfig(config);
    setSalvando(false);
    aoSalvar(config);
  }

  return (
    <ScrollView style={estilos.container} contentContainerStyle={estilos.conteudo}>
      <Text style={estilos.titulo}>Conectar ao servidor</Text>
      <Text style={estilos.ajuda}>
        Use o endereço do backend do AlterMe. Rodando no seu PC, é o IP dele na rede Wi-Fi, por
        exemplo http://192.168.0.10:8000.
      </Text>

      <Text style={estilos.rotulo}>URL da API</Text>
      <TextInput
        style={estilos.entrada}
        value={url}
        onChangeText={setUrl}
        placeholder="http://192.168.0.10:8000"
        placeholderTextColor={cores.textoSuave}
        autoCapitalize="none"
        autoCorrect={false}
        keyboardType="url"
      />

      <Text style={estilos.rotulo}>Token</Text>
      <TextInput
        style={estilos.entrada}
        value={token}
        onChangeText={setToken}
        placeholder="O mesmo API_TOKEN do .env"
        placeholderTextColor={cores.textoSuave}
        autoCapitalize="none"
        autoCorrect={false}
        secureTextEntry
      />
      <Text style={estilos.ajudaPequena}>O token fica guardado de forma criptografada no celular.</Text>

      <Pressable
        onPress={salvar}
        disabled={!valido || salvando}
        style={[estilos.botao, (!valido || salvando) && estilos.botaoDesativado]}
        accessibilityRole="button"
      >
        <Text style={estilos.botaoTexto}>{salvando ? 'Salvando…' : 'Salvar'}</Text>
      </Pressable>
    </ScrollView>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  conteudo: { padding: 20, gap: 8 },
  titulo: { fontSize: 22, fontWeight: '700', color: cores.texto },
  ajuda: { fontSize: 15, lineHeight: 21, color: cores.textoSuave, marginBottom: 12 },
  ajudaPequena: { fontSize: 13, color: cores.textoSuave },
  rotulo: { fontSize: 14, fontWeight: '600', color: cores.texto, marginTop: 8 },
  entrada: {
    height: 48,
    paddingHorizontal: 14,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: cores.borda,
    backgroundColor: cores.superficie,
    fontSize: 16,
    color: cores.texto,
  },
  botao: {
    marginTop: 20,
    height: 50,
    borderRadius: 14,
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: cores.primaria,
  },
  botaoDesativado: { opacity: 0.4 },
  botaoTexto: { color: cores.textoPrimaria, fontSize: 16, fontWeight: '600' },
});
