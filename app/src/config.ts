import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

const CHAVE_URL = 'alterme_api_url';
const CHAVE_TOKEN = 'alterme_api_token';

export type ConfigApi = {
  url: string;
  token: string;
};

// No celular, usa o armazenamento criptografado do sistema.
// No navegador (só para desenvolvimento), cai para o localStorage.
export const armazenamento = {
  async ler(chave: string): Promise<string | null> {
    if (Platform.OS === 'web') return globalThis.localStorage?.getItem(chave) ?? null;
    return SecureStore.getItemAsync(chave);
  },
  async gravar(chave: string, valor: string): Promise<void> {
    if (Platform.OS === 'web') {
      globalThis.localStorage?.setItem(chave, valor);
      return;
    }
    await SecureStore.setItemAsync(chave, valor);
  },
};

export async function carregarConfig(): Promise<ConfigApi> {
  const [url, token] = await Promise.all([
    armazenamento.ler(CHAVE_URL),
    armazenamento.ler(CHAVE_TOKEN),
  ]);
  return { url: url ?? '', token: token ?? '' };
}

/** Tira espaços e barras finais e coloca http:// se a pessoa esquecer. */
export function normalizarUrl(url: string): string {
  const limpa = url.trim().replace(/\/+$/, '');
  if (!limpa) return '';
  return /^https?:\/\//i.test(limpa) ? limpa : `http://${limpa}`;
}

export async function salvarConfig(config: ConfigApi): Promise<void> {
  await Promise.all([
    armazenamento.gravar(CHAVE_URL, normalizarUrl(config.url)),
    armazenamento.gravar(CHAVE_TOKEN, config.token.trim()),
  ]);
}

export function configCompleta(config: ConfigApi): boolean {
  return config.url.length > 0 && config.token.length > 0;
}

// Abas fixas que o usuário escondeu (Chat e Eu nunca somem)
const CHAVE_OCULTAS = 'alterme_abas_ocultas';

export async function carregarOcultas(): Promise<string[]> {
  try {
    const bruto = await armazenamento.ler(CHAVE_OCULTAS);
    const lista = bruto ? JSON.parse(bruto) : [];
    return Array.isArray(lista) ? lista.filter((x) => typeof x === 'string') : [];
  } catch {
    return [];
  }
}

export async function salvarOcultas(ocultas: string[]): Promise<void> {
  await armazenamento.gravar(CHAVE_OCULTAS, JSON.stringify(ocultas));
}
