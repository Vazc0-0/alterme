import { type ReactNode, useState } from 'react';
import { type LayoutChangeEvent, type StyleProp, StyleSheet, View, type ViewStyle } from 'react-native';
import Svg, { Polygon } from 'react-native-svg';

/** Contorno com "degraus" nos cantos (8px e 4px), o visual de pixel art. */
export function pontosPixel(l: number, a: number, d = 4): string {
  const p = [
    [0, 2 * d], [d, 2 * d], [d, d], [2 * d, d], [2 * d, 0],
    [l - 2 * d, 0], [l - 2 * d, d], [l - d, d], [l - d, 2 * d], [l, 2 * d],
    [l, a - 2 * d], [l - d, a - 2 * d], [l - d, a - d], [l - 2 * d, a - d], [l - 2 * d, a],
    [2 * d, a], [2 * d, a - d], [d, a - d], [d, a - 2 * d], [0, a - 2 * d],
  ];
  return p.map(([x, y]) => `${x},${y}`).join(' ');
}

type Props = {
  cor: string;
  borda?: string;
  children?: ReactNode;
  style?: StyleProp<ViewStyle>;
};

/** Caixa com cantos pixelados. O fundo é desenhado em SVG atrás do conteúdo. */
export function PixelBox({ cor, borda, children, style }: Props) {
  const [tam, setTam] = useState<{ l: number; a: number } | null>(null);
  const medir = (e: LayoutChangeEvent) => {
    const { width, height } = e.nativeEvent.layout;
    if (!tam || tam.l !== width || tam.a !== height) setTam({ l: width, a: height });
  };
  return (
    // zIndex 0 cria uma camada própria: o fundo (-1) fica atrás de tudo que está dentro
    <View style={[estilos.camada, style]} onLayout={medir}>
      {tam && tam.l > 20 && tam.a > 20 ? (
        <Svg width={tam.l} height={tam.a} style={estilos.fundo} pointerEvents="none">
          {borda ? <Polygon points={pontosPixel(tam.l, tam.a)} fill={borda} /> : null}
          <Polygon
            points={
              borda
                ? pontosPixel(tam.l - 4, tam.a - 4)
                    .split(' ')
                    .map((xy) => xy.split(',').map((n) => Number(n) + 2).join(','))
                    .join(' ')
                : pontosPixel(tam.l, tam.a)
            }
            fill={cor}
          />
        </Svg>
      ) : null}
      {children}
    </View>
  );
}

const estilos = StyleSheet.create({
  camada: { zIndex: 0 },
  fundo: { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, zIndex: -1 },
});
