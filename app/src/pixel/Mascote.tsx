import Svg, { Rect } from 'react-native-svg';

import type { Avatar } from '../api';
import { cores } from '../tema';

// Sem anti-aliasing: pixels com bordas retas
const NITIDO = { shapeRendering: 'crispEdges' } as object;

export const COR_NEON: Record<Avatar['capuz'], string> = {
  roxo: cores.roxo,
  ciano: cores.ciano,
  magenta: cores.magenta,
  lima: cores.lima,
  ambar: cores.ambar,
  grafite: cores.grafite,
};

export const COR_PELE: Record<Avatar['pele'], string> = {
  p1: '#FFE9DC',
  p2: '#FFD7C2',
  p3: '#E7B08A',
  p4: '#B87A52',
  p5: '#7A4A30',
};

const ESCURO = cores.sombra;
const BRILHO = '#E9FFFF';

type R = [number, number, number, number, string];

/** Monta o personagem 16x16 a partir das escolhas do editor. */
export function pixelsDoAvatar(a: Avatar): R[] {
  const capuz = COR_NEON[a.capuz];
  const roupa = COR_NEON[a.roupa];
  const pele = COR_PELE[a.pele];
  const visor = COR_NEON[a.cor_visor];
  const r: R[] = [];

  // Capuz
  r.push([4, 1, 7, 1, capuz], [3, 2, 10, 1, capuz], [2, 3, 12, 7, capuz]);
  // Rosto
  r.push([4, 4, 8, 5, pele]);
  if (a.rosto === 'visor') {
    r.push([4, 5, 8, 2, visor], [5, 5, 2, 1, BRILHO]);
  } else {
    r.push([5, 5, 2, 2, ESCURO], [9, 5, 2, 2, ESCURO], [5, 5, 1, 1, BRILHO], [9, 5, 1, 1, BRILHO]);
  }
  r.push([7, 8, 2, 1, ESCURO]);
  // Corpo, mãos e pés
  r.push([3, 10, 10, 4, roupa], [6, 10, 1, 2, BRILHO], [9, 10, 1, 2, BRILHO], [7, 12, 2, 1, cores.lima]);
  r.push([2, 11, 1, 2, pele], [13, 11, 1, 2, pele], [4, 14, 3, 2, ESCURO], [9, 14, 3, 2, ESCURO]);

  // Acessório (desenhado por cima)
  if (a.acessorio === 'antena') {
    r.push([11, 0, 1, 1, cores.lima], [11, 1, 1, 1, capuz]);
  } else if (a.acessorio === 'fone') {
    r.push([3, 0, 10, 1, ESCURO], [2, 1, 1, 2, ESCURO], [13, 1, 1, 2, ESCURO]);
    r.push([1, 4, 2, 4, ESCURO], [13, 4, 2, 4, ESCURO], [1, 5, 1, 2, visor], [14, 5, 1, 2, visor]);
  } else if (a.acessorio === 'coroa') {
    r.push([4, 0, 1, 1, cores.ambar], [7, 0, 2, 1, cores.ambar], [11, 0, 1, 1, cores.ambar]);
    r.push([4, 1, 8, 1, cores.ambar], [7, 1, 2, 1, cores.magenta]);
  }
  return r;
}

type Props = { avatar: Avatar; tamanho?: number };

export function Mascote({ avatar, tamanho = 80 }: Props) {
  return (
    <Svg
      width={tamanho}
      height={tamanho}
      viewBox="0 0 16 16"
      {...NITIDO}
      accessibilityLabel={`Personagem ${avatar.nome}`}
    >
      {pixelsDoAvatar(avatar).map(([x, y, l, h, c], i) => (
        <Rect key={i} x={x} y={y} width={l} height={h} fill={c} />
      ))}
    </Svg>
  );
}
