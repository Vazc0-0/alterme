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

/** Prazo de tarefa (YYYY-MM-DD) relativo a hoje: "hoje", "amanhã", "atrasada · 25/11", "sex, 04/12". */
export function formatarPrazo(prazo: string, hojeIso: string): { texto: string; atrasada: boolean } {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(prazo);
  if (!m) return { texto: prazo, atrasada: false };
  const alvo = Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  const h = /^(\d{4})-(\d{2})-(\d{2})/.exec(hojeIso);
  const base = h ? Date.UTC(Number(h[1]), Number(h[2]) - 1, Number(h[3])) : alvo;
  const dias = Math.round((alvo - base) / 86400000);
  const curto = `${m[3]}/${m[2]}`;
  if (dias < 0) return { texto: `atrasada · ${curto}`, atrasada: true };
  if (dias === 0) return { texto: 'hoje', atrasada: false };
  if (dias === 1) return { texto: 'amanhã', atrasada: false };
  return { texto: formatarDia(`${prazo}T00:00`), atrasada: false };
}

/** Data local de hoje como YYYY-MM-DD. */
export function hojeLocal(): string {
  const d = new Date();
  const p = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}

/** "SEX 27/11" a partir de YYYY-MM-DD. */
export function diaCurto(data: string): string {
  return formatarDia(`${data.slice(0, 10)}T00:00`).replace(',', '').toUpperCase();
}

/** "1h30" a partir de minutos. */
export function horas(minutos: number): string {
  const h = Math.floor(minutos / 60);
  const m = minutos % 60;
  if (h === 0) return `${m}min`;
  return m ? `${h}h${String(m).padStart(2, '0')}` : `${h}h`;
}

/** Dias entre duas datas YYYY-MM-DD (alvo - base). */
export function diasEntre(base: string, alvo: string): number {
  const d = (s: string) => Date.UTC(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10));
  return Math.round((d(alvo) - d(base)) / 86400000);
}
