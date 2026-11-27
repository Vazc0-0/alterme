import Svg, { Rect } from 'react-native-svg';

// Sem anti-aliasing: pixels com bordas retas
const NITIDO = { shapeRendering: 'crispEdges' } as object;

// Ícones 8x8 desenhados retângulo a retângulo: [x, y, largura, altura, vazado?]
type Ret = [number, number, number, number, boolean?];

const ICONES: Record<string, Ret[]> = {
  chat: [[0, 0, 8, 6], [1, 1, 6, 4, true], [1, 6, 2, 2]],
  hoje: [[3, 0, 2, 1], [1, 1, 6, 2], [0, 3, 8, 1], [1, 4, 6, 4], [3, 5, 2, 3, true]],
  facul: [[0, 2, 8, 2], [1, 1, 6, 1], [3, 0, 2, 1], [2, 4, 4, 2], [7, 4, 1, 3]],
  xp: [[3, 0, 2, 2], [0, 2, 8, 2], [1, 4, 6, 1], [1, 5, 2, 3], [5, 5, 2, 3], [3, 5, 2, 1]],
  eu: [[2, 0, 4, 1], [1, 1, 6, 4], [2, 2, 1, 1, true], [5, 2, 1, 1, true], [2, 5, 4, 1], [0, 6, 8, 2]],
  agenda: [[0, 1, 8, 7], [1, 3, 6, 4, true], [2, 0, 1, 2], [5, 0, 1, 2], [2, 4, 2, 2]],
  missao: [
    [6, 0, 2, 2], [5, 1, 1, 1], [4, 2, 1, 1], [3, 3, 1, 1], [2, 4, 1, 1],
    [1, 4, 1, 3], [0, 6, 4, 1], [0, 7, 1, 1],
  ],
  mic: [[3, 0, 2, 1], [2, 1, 4, 4], [1, 3, 1, 2], [6, 3, 1, 2], [2, 5, 4, 1], [3, 6, 2, 1], [2, 7, 4, 1]],
  parar: [[1, 1, 6, 6]],
  enviar: [[1, 0, 2, 8], [3, 1, 2, 6], [5, 2, 2, 4], [7, 3, 1, 2]],
  check: [[6, 1, 2, 2], [5, 3, 2, 1], [4, 4, 2, 1], [0, 3, 2, 2], [1, 4, 2, 2], [2, 5, 3, 2]],
  fogo: [[3, 0, 1, 1], [3, 1, 2, 1], [2, 2, 3, 1], [1, 3, 5, 1], [1, 4, 6, 3], [2, 7, 4, 1], [3, 5, 2, 2, true]],
  fantasma: [[2, 0, 4, 1], [1, 1, 6, 1], [0, 2, 8, 5], [2, 3, 1, 2, true], [5, 3, 1, 2, true], [0, 7, 2, 1], [3, 7, 2, 1], [6, 7, 2, 1]],
};

export type NomeIcone = keyof typeof ICONES;

type Props = { nome: NomeIcone; cor: string; fundo?: string; tamanho?: number };

export function IconePixel({ nome, cor, fundo = 'transparent', tamanho = 20 }: Props) {
  return (
    <Svg width={tamanho} height={tamanho} viewBox="0 0 8 8" {...NITIDO}>
      {ICONES[nome].map(([x, y, l, a, vazado], i) => (
        <Rect key={i} x={x} y={y} width={l} height={a} fill={vazado ? fundo : cor} />
      ))}
    </Svg>
  );
}
