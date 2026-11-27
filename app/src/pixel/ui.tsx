import type { ReactNode } from 'react';
import {
  ActivityIndicator,
  Pressable,
  type StyleProp,
  StyleSheet,
  Text,
  type TextStyle,
  View,
  type ViewStyle,
} from 'react-native';

import { cores, fontes } from '../tema';
import { PixelBox } from './PixelBox';

// A fonte de fliperama não tem maiúsculas acentuadas: "MISSÕES" vira "MISSOES"
const SEM_ACENTO: Record<string, string> = {
  Á: 'A', À: 'A', Â: 'A', Ã: 'A', É: 'E', Ê: 'E', Í: 'I', Ó: 'O', Ô: 'O', Õ: 'O', Ú: 'U', Ç: 'C',
  á: 'a', à: 'a', â: 'a', ã: 'a', é: 'e', ê: 'e', í: 'i', ó: 'o', ô: 'o', õ: 'o', ú: 'u', ç: 'c',
};
const semAcento = (t: ReactNode) =>
  typeof t === 'string' ? t.replace(/[ÁÀÂÃÉÊÍÓÔÕÚÇáàâãéêíóôõúç]/g, (c) => SEM_ACENTO[c]) : t;

/** Texto na fonte de fliperama (Press Start 2P). */
export function TextoPixel({
  children,
  tamanho = 9,
  cor = cores.texto,
  style,
}: {
  children: ReactNode;
  tamanho?: number;
  cor?: string;
  style?: StyleProp<TextStyle>;
}) {
  return (
    <Text style={[{ fontFamily: fontes.pixel, fontSize: tamanho, color: cor, lineHeight: tamanho * 1.6 }, style]}>
      {Array.isArray(children) ? children.map(semAcento) : semAcento(children)}
    </Text>
  );
}

export function Rotulo({ children }: { children: ReactNode }) {
  return (
    <TextoPixel tamanho={9} cor={cores.textoSuave} style={estilos.rotulo}>
      {children}
    </TextoPixel>
  );
}

/** Barra em segmentos, estilo vida/XP de jogo. */
export function BarraSegmentos({
  fracao,
  cor,
  segmentos = 12,
  altura = 10,
  fundo = cores.fundo,
}: {
  fracao: number;
  cor: string;
  segmentos?: number;
  altura?: number;
  fundo?: string;
}) {
  const cheios = Math.round(Math.max(0, Math.min(1, fracao)) * segmentos);
  return (
    <View style={[estilos.barra, { height: altura }]}>
      {Array.from({ length: segmentos }, (_, i) => (
        <View key={i} style={[estilos.segmento, { backgroundColor: i < cheios ? cor : fundo }]} />
      ))}
    </View>
  );
}

type BotaoProps = {
  rotulo: string;
  aoTocar: () => void;
  cor?: string;
  corTexto?: string;
  desativado?: boolean;
  carregando?: boolean;
  borda?: string;
  style?: StyleProp<ViewStyle>;
  rotuloAcessivel?: string;
};

export function BotaoPixel({
  rotulo,
  aoTocar,
  cor = cores.lima,
  corTexto = cores.textoEscuro,
  desativado,
  carregando,
  borda,
  style,
  rotuloAcessivel,
}: BotaoProps) {
  return (
    <Pressable
      onPress={aoTocar}
      disabled={desativado || carregando}
      accessibilityRole="button"
      accessibilityLabel={rotuloAcessivel ?? rotulo}
      style={({ pressed }) => [style, (desativado || pressed) && { opacity: desativado ? 0.4 : 0.8 }]}
    >
      <PixelBox cor={cor} borda={borda} style={estilos.botao}>
        {carregando ? (
          <ActivityIndicator color={corTexto} size="small" />
        ) : (
          <TextoPixel tamanho={10} cor={corTexto}>
            {rotulo}
          </TextoPixel>
        )}
      </PixelBox>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  rotulo: { letterSpacing: 1, marginTop: 6 },
  barra: { flexDirection: 'row', gap: 3 },
  segmento: { flex: 1 },
  botao: { minHeight: 46, paddingHorizontal: 14, alignItems: 'center', justifyContent: 'center' },
});

/** Topo das telas: marca em magenta, título grande e um espaço à direita. */
export function Cabecalho({ titulo, direita }: { titulo: string; direita?: ReactNode }) {
  return (
    <View style={estilosCab.cab}>
      <View style={estilosCab.textos}>
        <TextoPixel tamanho={10} cor={cores.magenta} style={estilosCab.marca}>
          ALTER//ME
        </TextoPixel>
        <TextoPixel tamanho={15}>{titulo}</TextoPixel>
      </View>
      {direita}
    </View>
  );
}

/** Selo "LV 7" com a barrinha de XP. */
export function SeloNivel({ nivel, fracao }: { nivel: number; fracao: number }) {
  return (
    <PixelBox cor={cores.cartaoForte} style={estilosCab.selo}>
      <TextoPixel tamanho={9} cor={cores.lima}>
        LV {nivel}
      </TextoPixel>
      <View style={estilosCab.seloBarra}>
        <View style={[estilosCab.seloCheio, { width: `${Math.round(fracao * 100)}%` }]} />
      </View>
    </PixelBox>
  );
}

/** Aviso ou erro em uma caixinha. */
export function Aviso({ texto, erro }: { texto: string; erro?: boolean }) {
  return (
    <PixelBox cor={erro ? cores.fundoErro : cores.cartao} style={estilosCab.aviso}>
      <Text style={[estilosCab.avisoTexto, erro && { color: cores.erro }]}>{texto}</Text>
    </PixelBox>
  );
}

const estilosCab = StyleSheet.create({
  cab: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 20,
    paddingTop: 18,
    paddingBottom: 12,
  },
  textos: { gap: 4, flexShrink: 1 },
  marca: { letterSpacing: 2 },
  selo: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 12, paddingVertical: 9 },
  seloBarra: { width: 54, height: 8, backgroundColor: cores.fundo },
  seloCheio: { height: 8, backgroundColor: cores.lima },
  aviso: { paddingHorizontal: 14, paddingVertical: 12 },
  avisoTexto: { fontFamily: fontes.texto, fontSize: 14, lineHeight: 20, color: cores.textoSuave },
});
