import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';

import { carregarConfig, type ConfigApi, configCompleta } from './src/config';
import { TelaChat } from './src/telas/TelaChat';
import { TelaConfig } from './src/telas/TelaConfig';
import { cores } from './src/tema';

type Tela = 'chat' | 'config';

export default function App() {
  const [config, setConfig] = useState<ConfigApi | null>(null);
  const [tela, setTela] = useState<Tela>('chat');

  useEffect(() => {
    carregarConfig().then((c) => {
      setConfig(c);
      if (!configCompleta(c)) setTela('config');
    });
  }, []);

  return (
    <SafeAreaProvider>
      <SafeAreaView style={estilos.container} edges={['top', 'bottom']}>
        <StatusBar style="dark" />
        <View style={estilos.cabecalho}>
          <Text style={estilos.titulo}>AlterMe</Text>
          {config && configCompleta(config) && (
            <Pressable
              onPress={() => setTela(tela === 'chat' ? 'config' : 'chat')}
              accessibilityRole="button"
              hitSlop={12}
            >
              <Text style={estilos.acao}>{tela === 'chat' ? 'Configurar' : 'Voltar'}</Text>
            </Pressable>
          )}
        </View>

        {config === null ? (
          <View style={estilos.carregando}>
            <ActivityIndicator color={cores.primaria} />
          </View>
        ) : tela === 'config' ? (
          <TelaConfig
            inicial={config}
            aoSalvar={(nova) => {
              setConfig(nova);
              setTela('chat');
            }}
          />
        ) : (
          <TelaChat config={config} />
        )}
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.superficie },
  cabecalho: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: cores.borda,
  },
  titulo: { fontSize: 20, fontWeight: '700', color: cores.texto },
  acao: { fontSize: 15, fontWeight: '600', color: cores.primaria },
  carregando: { flex: 1, alignItems: 'center', justifyContent: 'center' },
});
