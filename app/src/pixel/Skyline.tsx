import Svg, { Rect } from 'react-native-svg';

// Sem anti-aliasing: pixels com bordas retas
const NITIDO = { shapeRendering: 'crispEdges' } as object;

// Cidade à noite com lua, em pixel art (viewBox 120x40)
const PIXELS: [number, number, number, number, string][] = [
  [100, 4, 6, 1, '#FFE9A8'],
  [99, 5, 8, 1, '#FFE9A8'],
  [98, 6, 10, 4, '#FFE9A8'],
  [99, 10, 8, 1, '#FFE9A8'],
  [100, 11, 6, 1, '#FFE9A8'],
  [101, 7, 2, 2, '#F2CF7A'],
  [12, 3, 1, 1, '#F4EEFF'],
  [40, 6, 1, 1, '#F4EEFF'],
  [70, 2, 1, 1, '#F4EEFF'],
  [88, 14, 1, 1, '#F4EEFF'],
  [0, 26, 14, 14, '#1B1440'],
  [14, 20, 10, 20, '#241A55'],
  [24, 29, 12, 11, '#1B1440'],
  [36, 16, 9, 24, '#2F2270'],
  [45, 24, 14, 16, '#1B1440'],
  [59, 12, 8, 28, '#241A55'],
  [67, 22, 12, 18, '#1B1440'],
  [79, 18, 10, 22, '#2F2270'],
  [89, 27, 13, 13, '#1B1440'],
  [102, 21, 9, 19, '#241A55'],
  [111, 28, 9, 12, '#1B1440'],
  [16, 23, 1, 1, '#FFB547'],
  [20, 27, 1, 1, '#3EF2FF'],
  [38, 19, 1, 1, '#FF4FD8'],
  [41, 25, 1, 1, '#FFB547'],
  [61, 15, 1, 1, '#3EF2FF'],
  [63, 21, 1, 1, '#FFB547'],
  [61, 30, 1, 1, '#FF4FD8'],
  [82, 22, 1, 1, '#3EF2FF'],
  [85, 29, 1, 1, '#FFB547'],
  [104, 24, 1, 1, '#FF4FD8'],
  [107, 31, 1, 1, '#3EF2FF'],
  [59, 10, 8, 2, '#FF4FD8'],
];

export function Skyline({ largura, altura }: { largura: number; altura: number }) {
  return (
    <Svg width={largura} height={altura} viewBox="0 0 120 40" preserveAspectRatio="xMidYMax slice" {...NITIDO}>
      {PIXELS.map(([x, y, l, a, c], i) => (
        <Rect key={i} x={x} y={y} width={l} height={a} fill={c} />
      ))}
    </Svg>
  );
}
