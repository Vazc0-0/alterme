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
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';

import {
  type AbaUsuario,
  type Avatar,
  AVATAR_PADRAO,
  buscarPerfil,
  type Jogador,
  listarAbas,
} from './src/api';
import {
  carregarConfig,
  carregarOcultas,
  type ConfigApi,
  configCompleta,
  salvarOcultas,
} from './src/config';
import { COR_NEON } from './src/pixel/Mascote';
import { IconePixel, type NomeIcone } from './src/pixel/icones';
import { PixelBox } from './src/pixel/PixelBox';
import { TextoPixel } from './src/pixel/ui';
import { cores } from './src/tema';
import { type Aba, type AbaFixa, FIXAS_OCULTAVEIS } from './src/navegacao';
import { TelaAba } from './src/telas/TelaAba';
import { type ControleChat, TelaChat } from './src/telas/TelaChat';
import { TelaConfig } from './src/telas/TelaConfig';
import { TelaEditorAba } from './src/telas/TelaEditorAba';
import { TelaEstudos } from './src/telas/TelaEstudos';
import { TelaFaculdade } from './src/telas/TelaFaculdade';
import { TelaHoje } from './src/telas/TelaHoje';
import { TelaPersonagem } from './src/telas/TelaPersonagem';

const ABAS: { id: AbaFixa; rotulo: string; icone: NomeIcone }[] = [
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
  const [abasUsuario, setAbasUsuario] = useState<AbaUsuario[]>([]);
  const [ocultas, setOcultas] = useState<string[]>([]);
  // Muda quando o chat altera uma aba, para a tela dela recarregar
  const [versaoAbas, setVersaoAbas] = useState(0);
  const chat = useRef<ControleChat>(null);

  useEffect(() => {
    carregarOcultas().then((o) => {
      setOcultas(o);
      // Se Hoje está escondida, abre no Chat
      if (o.includes('hoje')) setAba((atual) => (atual === 'hoje' ? 'chat' : atual));
    });
  }, []);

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

  const atualizarAbas = useCallback(() => {
    if (!config || !configCompleta(config)) return;
    listarAbas(config)
      .then(setAbasUsuario)
      .catch(() => undefined);
  }, [config]);

  useEffect(atualizarAbas, [atualizarAbas]);

  function depoisDoChat() {
    atualizarPerfil();
    atualizarAbas();
    setVersaoAbas((v) => v + 1);
  }

  function alternarOculta(id: string) {
    const novas = ocultas.includes(id) ? ocultas.filter((o) => o !== id) : [...ocultas, id];
    setOcultas(novas);
    salvarOcultas(novas);
  }

  function irPara(nova: Aba) {
    setVisita((v) => v + 1);
    setAba(nova);
    if (nova !== 'chat') atualizarPerfil();
    atualizarAbas();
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
              <TelaChat ref={chat} config={config} avatar={avatar} aoMudar={depoisDoChat} />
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
                abas={abasUsuario}
                ocultas={ocultas}
                aoAlternarOculta={alternarOculta}
                irPara={irPara}
              />
            )}
            {aba.startsWith('u') && (
              <TelaAba
                key={`${aba}-${visita}-${versaoAbas}`}
                config={config}
                abaId={Number(aba.slice(1))}
                aoEditar={() => irPara(`editar${Number(aba.slice(1))}`)}
                aoMudar={atualizarAbas}
              />
            )}
            {(aba === 'nova' || aba.startsWith('editar')) && (
              <TelaEditorAba
                key={aba}
                config={config}
                aba={abasUsuario.find((a) => `editar${a.id}` === aba)}
                aoSalvar={(salva) => {
                  atualizarAbas();
                  irPara(`u${salva.id}`);
                }}
                aoApagar={() => {
                  atualizarAbas();
                  irPara('eu');
                }}
                aoCancelar={() => irPara(aba === 'nova' ? 'eu' : `u${Number(aba.slice(6))}`)}
              />
            )}
          </>
        ) : (
          <TelaConfig inicial={config} aoSalvar={setConfig} />
        )}

        {pronto && (
          <View style={estilos.abasFundo}>
            <ScrollView
              horizontal
              showsHorizontalScrollIndicator={false}
              contentContainerStyle={estilos.abas}
              accessibilityRole="tablist"
            >
              {ABAS.filter((a) => !ocultas.includes(a.id)).map((a) => (
                <BotaoAba key={a.id} {...a} ativa={aba === a.id} aoTocar={() => irPara(a.id)} />
              ))}
              {abasUsuario.map((a) => (
                <BotaoAba
                  key={`u${a.id}`}
                  rotulo={a.nome}
                  icone={a.icone}
                  corAtiva={COR_NEON[a.cor]}
                  colorida
                  selo={a.tipo === 'lista' ? a.abertos : 0}
                  ativa={aba === `u${a.id}` || aba === `editar${a.id}`}
                  aoTocar={() => irPara(`u${a.id}`)}
                />
              ))}
              <BotaoAba rotulo="NOVA" icone="mais" ativa={aba === 'nova'} aoTocar={() => irPara('nova')} />
            </ScrollView>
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
  corAtiva?: string;
  selo?: number;
  /** Abas do usuário mostram o ícone na cor delas mesmo sem estar ativas */
  colorida?: boolean;
};

function BotaoAba({
  rotulo,
  icone,
  ativa,
  aoTocar,
  corAtiva = cores.lima,
  selo = 0,
  colorida = false,
}: BotaoAbaProps) {
  const cor = ativa ? cores.textoEscuro : cores.textoSuave;
  const curto = rotulo.length > 7 ? `${rotulo.slice(0, 6)}.` : rotulo;
  return (
    <Pressable
      onPress={aoTocar}
      style={estilos.botaoAba}
      accessibilityRole="tab"
      accessibilityLabel={rotulo.toUpperCase()}
      accessibilityState={{ selected: ativa }}
    >
      <PixelBox cor={ativa ? corAtiva : 'transparent'} style={estilos.botaoAbaCaixa}>
        <IconePixel nome={icone} cor={ativa || !colorida ? cor : corAtiva} fundo={ativa ? corAtiva : cores.barra} />
        <TextoPixel tamanho={7} cor={cor}>
          {curto.toUpperCase()}
        </TextoPixel>
        {selo > 0 && !ativa ? (
          <View style={[estilos.selo, { backgroundColor: corAtiva }]}>
            <TextoPixel tamanho={6} cor={cores.textoEscuro}>
              {selo > 99 ? '99' : String(selo)}
            </TextoPixel>
          </View>
        ) : null}
      </PixelBox>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  centro: { alignItems: 'center', justifyContent: 'center' },
  aba: { flex: 1 },
  oculta: { display: 'none' },
  abasFundo: { backgroundColor: cores.barra, borderTopWidth: 2, borderTopColor: cores.hero },
  abas: { flexDirection: 'row', gap: 4, paddingHorizontal: 8, paddingTop: 10, paddingBottom: 12, flexGrow: 1 },
  botaoAba: { minWidth: 66, flexGrow: 1 },
  botaoAbaCaixa: { alignItems: 'center', gap: 6, paddingVertical: 8, paddingHorizontal: 4, minHeight: 48 },
  selo: { position: 'absolute', top: 2, right: 6, minWidth: 16, height: 14, paddingHorizontal: 2, alignItems: 'center', justifyContent: 'center' },
});
