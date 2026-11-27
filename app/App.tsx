import { PressStart2P_400Regular } from '@expo-google-fonts/press-start-2p';
import {
  SpaceGrotesk_400Regular,
  SpaceGrotesk_500Medium,
  SpaceGrotesk_700Bold,
} from '@expo-google-fonts/space-grotesk';
import { VT323_400Regular } from '@expo-google-fonts/vt323';
import { useFonts } from 'expo-font';
import { StatusBar } from 'expo-status-bar';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';

import { type Avatar, AVATAR_PADRAO, buscarPerfil, type Jogador } from './src/api';
import { carregarConfig, type ConfigApi, configCompleta } from './src/config';
import { IconePixel, type NomeIcone } from './src/pixel/icones';
import { PixelBox } from './src/pixel/PixelBox';
import { TextoPixel } from './src/pixel/ui';
import { cores } from './src/tema';
import { type ControleChat, TelaChat } from './src/telas/TelaChat';
import { TelaConfig } from './src/telas/TelaConfig';
import { TelaEstudos } from './src/telas/TelaEstudos';
import { TelaFaculdade } from './src/telas/TelaFaculdade';
import { TelaHoje } from './src/telas/TelaHoje';
import { TelaPersonagem } from './src/telas/TelaPersonagem';

export type Aba = 'chat' | 'hoje' | 'facul' | 'xp' | 'eu';

const ABAS: { id: Aba; rotulo: string; icone: NomeIcone }[] = [
  { id: 'chat', rotulo: 'CHAT', icone: 'chat' },
  { id: 'hoje', rotulo: 'HOJE', icone: 'hoje' },
  { id: 'facul', rotulo: 'FACUL', icone: 'facul' },
  { id: 'xp', rotulo: 'XP', icone: 'xp' },
  { id: 'eu', rotulo: 'EU', icone: 'eu' },
];

export default function App() {
  const [fontesProntas] = useFonts({
    PressStart2P_400Regular,
    VT323_400Regular,
    SpaceGrotesk_400Regular,
    SpaceGrotesk_500Medium,
    SpaceGrotesk_700Bold,
  });
  const [config, setConfig] = useState<ConfigApi | null>(null);
  const [aba, setAba] = useState<Aba>('hoje');
  // Muda a cada visita a uma aba, para ela recarregar os dados
  const [visita, setVisita] = useState(1);
  const [avatar, setAvatar] = useState<Avatar>(AVATAR_PADRAO);
  const [jogador, setJogador] = useState<Jogador | null>(null);
  const chat = useRef<ControleChat>(null);

  useEffect(() => {
    carregarConfig().then((c) => {
      setConfig(c);
      if (!configCompleta(c)) setAba('eu');
    });
  }, []);

  const pronto = config !== null && configCompleta(config);

  const atualizarPerfil = useCallback(() => {
    if (!config || !configCompleta(config)) return;
    buscarPerfil(config)
      .then((p) => {
        setAvatar(p.avatar);
        setJogador(p.jogador);
      })
      .catch(() => undefined); // sem servidor, fica o personagem padrão
  }, [config]);

  useEffect(atualizarPerfil, [atualizarPerfil]);

  function irPara(nova: Aba) {
    setVisita((v) => v + 1);
    setAba(nova);
    if (nova !== 'chat') atualizarPerfil();
  }

  function pedirAoChat(texto: string) {
    irPara('chat');
    chat.current?.enviarTexto(texto);
  }

  if (!fontesProntas || config === null) {
    return (
      <View style={[estilos.container, estilos.centro]}>
        <ActivityIndicator color={cores.lima} />
      </View>
    );
  }

  return (
    <SafeAreaProvider>
      <SafeAreaView style={estilos.container} edges={['top', 'bottom']}>
        <StatusBar style="light" />

        {pronto ? (
          <>
            {/* O chat fica sempre montado para não perder a conversa */}
            <View style={[estilos.aba, aba !== 'chat' && estilos.oculta]}>
              <TelaChat ref={chat} config={config} avatar={avatar} aoMudar={atualizarPerfil} />
            </View>
            {aba === 'hoje' && (
              <TelaHoje key={visita} config={config} avatar={avatar} irPara={irPara} />
            )}
            {aba === 'facul' && <TelaFaculdade key={visita} config={config} />}
            {aba === 'xp' && (
              <TelaEstudos key={visita} config={config} avatar={avatar} aoMontarSemana={pedirAoChat} />
            )}
            {aba === 'eu' && (
              <TelaPersonagem
                key={visita}
                config={config}
                avatar={avatar}
                jogador={jogador}
                aoSalvarAvatar={setAvatar}
                aoSalvarConfig={setConfig}
              />
            )}
          </>
        ) : (
          <TelaConfig inicial={config} aoSalvar={setConfig} />
        )}

        {pronto && (
          <View style={estilos.abas} accessibilityRole="tablist">
            {ABAS.map((a) => (
              <BotaoAba key={a.id} {...a} ativa={aba === a.id} aoTocar={() => irPara(a.id)} />
            ))}
          </View>
        )}
      </SafeAreaView>
    </SafeAreaProvider>
  );
}

type BotaoAbaProps = {
  rotulo: string;
  icone: NomeIcone;
  ativa: boolean;
  aoTocar: () => void;
};

function BotaoAba({ rotulo, icone, ativa, aoTocar }: BotaoAbaProps) {
  const cor = ativa ? cores.textoEscuro : cores.textoSuave;
  return (
    <Pressable
      onPress={aoTocar}
      style={estilos.botaoAba}
      accessibilityRole="tab"
      accessibilityLabel={rotulo}
      accessibilityState={{ selected: ativa }}
    >
      <PixelBox cor={ativa ? cores.lima : 'transparent'} style={estilos.botaoAbaCaixa}>
        <IconePixel nome={icone} cor={cor} fundo={ativa ? cores.lima : cores.barra} />
        <TextoPixel tamanho={7} cor={cor}>
          {rotulo}
        </TextoPixel>
      </PixelBox>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  centro: { alignItems: 'center', justifyContent: 'center' },
  aba: { flex: 1 },
  oculta: { display: 'none' },
  abas: {
    flexDirection: 'row',
    gap: 6,
    paddingHorizontal: 10,
    paddingTop: 10,
    paddingBottom: 12,
    backgroundColor: cores.barra,
    borderTopWidth: 2,
    borderTopColor: cores.hero,
  },
  botaoAba: { flex: 1 },
  botaoAbaCaixa: { alignItems: 'center', gap: 6, paddingVertical: 8, minHeight: 48 },
});
