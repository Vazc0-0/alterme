// Formata datas lendo direto a string ISO que o backend manda (já no fuso do usuário).
// Assim não dependemos do fuso do aparelho nem do suporte a Intl do motor JS.

const DIAS = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];

type Partes = { ano: number; mes: number; dia: number; hora: string; minuto: string };

function partes(iso: string): Partes | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(iso);
  if (!m) return null;
  return { ano: Number(m[1]), mes: Number(m[2]), dia: Number(m[3]), hora: m[4], minuto: m[5] };
}

/** "sáb, 28/11" */
export function formatarDia(iso: string): string {
  const p = partes(iso);
  if (!p) return iso;
  const diaSemana = DIAS[new Date(p.ano, p.mes - 1, p.dia).getDay()];
  return `${diaSemana}, ${String(p.dia).padStart(2, '0')}/${String(p.mes).padStart(2, '0')}`;
}

/** "10:00" */
export function formatarHora(iso: string): string {
  const p = partes(iso);
  return p ? `${p.hora}:${p.minuto}` : iso;
}

/** "sáb, 28/11 · 10:00–11:00" */
export function formatarIntervalo(inicio: string, fim: string): string {
  const mesmoDia = inicio.slice(0, 10) === fim.slice(0, 10);
  if (mesmoDia) return `${formatarDia(inicio)} · ${formatarHora(inicio)}–${formatarHora(fim)}`;
  return `${formatarDia(inicio)} ${formatarHora(inicio)} → ${formatarDia(fim)} ${formatarHora(fim)}`;
}
