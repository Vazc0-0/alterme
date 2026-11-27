import {
  RecordingPresets,
  requestRecordingPermissionsAsync,
  setAudioModeAsync,
  useAudioRecorder,
  useAudioRecorderState,
} from 'expo-audio';
import { useEffect, useRef, useState } from 'react';
import { Pressable, StyleSheet, Text } from 'react-native';

import { IconePixel } from '../pixel/icones';
import { PixelBox } from '../pixel/PixelBox';
import { cores, fontes } from '../tema';

const DURACAO_MAXIMA_MS = 2 * 60 * 1000; // 2 minutos
const DURACAO_MINIMA_MS = 600; // toques acidentais não viram mensagem

type Props = {
  desativado: boolean;
  aoGravar: (uri: string) => void;
  aoErro: (mensagem: string) => void;
  aoMudarGravacao?: (gravando: boolean) => void;
};

export function BotaoMicrofone({ desativado, aoGravar, aoErro, aoMudarGravacao }: Props) {
  const gravador = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const estado = useAudioRecorderState(gravador, 250);
  const [preparando, setPreparando] = useState(false);
  const parando = useRef(false);

  const gravando = estado.isRecording;

  useEffect(() => {
    aoMudarGravacao?.(gravando);
  }, [gravando, aoMudarGravacao]);

  // Para sozinho ao chegar no limite
  useEffect(() => {
    if (gravando && estado.durationMillis >= DURACAO_MAXIMA_MS) {
      parar();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gravando, estado.durationMillis]);

  async function comecar() {
    setPreparando(true);
    try {
      const permissao = await requestRecordingPermissionsAsync();
      if (!permissao.granted) {
        aoErro('Preciso de permissão para usar o microfone. Libere nas configurações do aparelho.');
        return;
      }
      await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
      await gravador.prepareToRecordAsync();
      gravador.record();
    } catch {
      aoErro('Não consegui começar a gravar.');
    } finally {
      setPreparando(false);
    }
  }

  async function parar() {
    if (parando.current) return;
    parando.current = true;
    const duracao = estado.durationMillis;
    try {
      await gravador.stop();
      await setAudioModeAsync({ allowsRecording: false, playsInSilentMode: true });
      if (duracao < DURACAO_MINIMA_MS) {
        aoErro('Áudio muito curto. Toque no microfone, fale e toque de novo para enviar.');
      } else if (gravador.uri) {
        aoGravar(gravador.uri);
      } else {
        aoErro('A gravação não foi salva. Tente de novo.');
      }
    } catch {
      aoErro('Não consegui finalizar a gravação.');
    } finally {
      parando.current = false;
    }
  }

  const segundos = Math.floor(estado.durationMillis / 1000);
  const tempo = `${Math.floor(segundos / 60)}:${String(segundos % 60).padStart(2, '0')}`;

  const bloqueado = (desativado && !gravando) || preparando;
  return (
    <Pressable
      onPress={gravando ? parar : comecar}
      disabled={bloqueado}
      style={({ pressed }) => [bloqueado && estilos.desativado, pressed && estilos.pressionado]}
      accessibilityRole="button"
      accessibilityLabel={gravando ? 'Parar e enviar áudio' : 'Gravar mensagem de voz'}
    >
      <PixelBox cor={gravando ? cores.erro : cores.magenta} style={[estilos.botao, gravando && estilos.gravando]}>
        <IconePixel nome={gravando ? 'parar' : 'mic'} cor={cores.textoEscuro} tamanho={20} />
        {gravando ? <Text style={estilos.tempo}>{tempo}</Text> : null}
      </PixelBox>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  botao: { height: 48, minWidth: 48, flexDirection: 'row', gap: 6, alignItems: 'center', justifyContent: 'center' },
  gravando: { paddingHorizontal: 12 },
  desativado: { opacity: 0.4 },
  pressionado: { opacity: 0.8 },
  tempo: { fontFamily: fontes.digital, fontSize: 24, color: cores.textoEscuro },
});
