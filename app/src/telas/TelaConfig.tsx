import { useState } from 'react';
import { ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import { type ConfigApi, normalizarUrl, salvarConfig } from '../config';
import { Mascote } from '../pixel/Mascote';
import { PixelBox } from '../pixel/PixelBox';
import { BotaoPixel, Rotulo, TextoPixel } from '../pixel/ui';
import { AVATAR_PADRAO } from '../api';
import { cores, fontes } from '../tema';

type Props = {
  inicial: ConfigApi;
  aoSalvar: (config: ConfigApi) => void;
  /** Dentro da tela de personagem (sem cabeçalho próprio). */
  embutida?: boolean;
};

export function TelaConfig({ inicial, aoSalvar, embutida }: Props) {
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

  const campos = (
    <View style={estilos.campos}>
      <Text style={estilos.ajuda}>
        Endereço do backend do AlterMe. Rodando no seu PC, é o IP dele no Wi-Fi, por exemplo
        http://192.168.0.10:8000.
      </Text>

      <Rotulo>URL DA API</Rotulo>
      <PixelBox cor={cores.cartao} style={estilos.caixa}>
        <TextInput
          style={estilos.entrada}
          value={url}
          onChangeText={setUrl}
          placeholder="http://192.168.0.10:8000"
          placeholderTextColor={cores.textoSuave}
          autoCapitalize="none"
          autoCorrect={false}
          keyboardType="url"
          accessibilityLabel="URL da API"
        />
      </PixelBox>

      <Rotulo>TOKEN</Rotulo>
      <PixelBox cor={cores.cartao} style={estilos.caixa}>
        <TextInput
          style={estilos.entrada}
          value={token}
          onChangeText={setToken}
          placeholder="o mesmo API_TOKEN do .env"
          placeholderTextColor={cores.textoSuave}
          autoCapitalize="none"
          autoCorrect={false}
          secureTextEntry
          accessibilityLabel="Token"
        />
      </PixelBox>
      <Text style={estilos.ajudaPequena}>O token fica guardado criptografado no celular.</Text>

      <BotaoPixel
        rotulo={salvando ? 'SALVANDO...' : 'CONECTAR'}
        aoTocar={salvar}
        desativado={!valido || salvando}
        cor={cores.ciano}
        style={estilos.botao}
      />
    </View>
  );

  if (embutida) return campos;

  return (
    <ScrollView style={estilos.container} contentContainerStyle={estilos.conteudo}>
      <View style={estilos.boasVindas}>
        <Mascote avatar={AVATAR_PADRAO} tamanho={96} />
        <TextoPixel tamanho={10} cor={cores.magenta}>
          ALTER//ME
        </TextoPixel>
        <TextoPixel tamanho={14}>CONECTAR</TextoPixel>
      </View>
      {campos}
    </ScrollView>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  conteudo: { padding: 20, gap: 12 },
  boasVindas: { alignItems: 'center', gap: 10, marginVertical: 20 },
  campos: { gap: 8 },
  ajuda: { fontFamily: fontes.texto, fontSize: 14, lineHeight: 20, color: cores.textoSuave },
  ajudaPequena: { fontFamily: fontes.texto, fontSize: 12, color: cores.textoSuave },
  caixa: { minHeight: 48, justifyContent: 'center' },
  entrada: { paddingHorizontal: 14, paddingVertical: 12, fontFamily: fontes.texto, fontSize: 15, color: cores.texto },
  botao: { marginTop: 14 },
});
