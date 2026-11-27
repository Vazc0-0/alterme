import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';

import { carregarConfig, type ConfigApi, configCompleta } from './src/config';
import { TelaChat } from './src/telas/TelaChat';
import { TelaConfig } from './src/telas/TelaConfig';
import { TelaHoje } from './src/telas/TelaHoje';
import { cores } from './src/tema';

type Aba = 'chat' | 'hoje';

export default function App() {
  const [config, setConfig] = useState<ConfigApi | null>(null);
  const [configurando, setConfigurando] = useState(false);
  const [aba, setAba] = useState<Aba>('chat');
  // Muda a cada visita à aba Hoje, para ela recarregar os dados
  const [visitaHoje, setVisitaHoje] = useState(0);

  useEffect(() => {
    carregarConfig().then((c) => {
      setConfig(c);
      if (!configCompleta(c)) setConfigurando(true);
    });
  }, []);

  const pronto = config !== null && configCompleta(config);

  function irPara(nova: Aba) {
    if (nova === 'hoje') setVisitaHoje((v) => v + 1);
    setAba(nova);
  }

  return (
    <SafeAreaProvider>
      <SafeAreaView style={estilos.container} edges={['top', 'bottom']}>
        <StatusBar style="dark" />
        <View style={estilos.cabecalho}>
          <Text style={estilos.titulo}>AlterMe</Text>
          {pronto && (
            <Pressable
              onPress={() => setConfigurando(!configurando)}
              accessibilityRole="button"
              hitSlop={12}
            >
              <Text style={estilos.acao}>{configurando ? 'Voltar' : 'Configurar'}</Text>
            </Pressable>
          )}
        </View>

        {config === null ? (
          <View style={estilos.centro}>
            <ActivityIndicator color={cores.primaria} />
          </View>
        ) : configurando || !pronto ? (
          <TelaConfig
            inicial={config}
            aoSalvar={(nova) => {
              setConfig(nova);
              setConfigurando(false);
            }}
          />
        ) : (
          <>
            {/* As duas abas ficam montadas para o chat não perder a conversa */}
            <View style={[estilos.aba, aba !== 'chat' && estilos.oculta]}>
              <TelaChat config={config} />
            </View>
            <View style={[estilos.aba, aba !== 'hoje' && estilos.oculta]}>
              {visitaHoje > 0 && <TelaHoje key={visitaHoje} config={config} />}
            </View>

            <View style={estilos.abas} accessibilityRole="tablist">
              <BotaoAba rotulo="💬 Chat" ativa={aba === 'chat'} aoTocar={() => irPara('chat')} />
              <BotaoAba rotulo="📅 Hoje" ativa={aba === 'hoje'} aoTocar={() => irPara('hoje')} />
            </View>
          </>
        )}
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

function BotaoAba({ rotulo, ativa, aoTocar }: { rotulo: string; ativa: boolean; aoTocar: () => void }) {
  return (
    <Pressable
      onPress={aoTocar}
      style={[estilos.botaoAba, ativa && estilos.botaoAbaAtiva]}
      accessibilityRole="tab"
      accessibilityState={{ selected: ativa }}
    >
      <Text style={[estilos.botaoAbaTexto, ativa && estilos.botaoAbaTextoAtivo]}>{rotulo}</Text>
    </Pressable>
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
  centro: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  aba: { flex: 1 },
  oculta: { display: 'none' },
  abas: {
    flexDirection: 'row',
    gap: 8,
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderTopWidth: 1,
    borderTopColor: cores.borda,
    backgroundColor: cores.superficie,
  },
  botaoAba: { flex: 1, height: 44, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  botaoAbaAtiva: { backgroundColor: cores.primariaSuave },
  botaoAbaTexto: { fontSize: 15, fontWeight: '600', color: cores.textoSuave },
  botaoAbaTextoAtivo: { color: cores.primaria },
});
