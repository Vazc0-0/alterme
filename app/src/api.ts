import type { ConfigApi } from './config';

export type EventoProposto = {
  titulo: string;
  inicio: string; // ISO com fuso, ex.: 2026-11-28T10:00:00-03:00
  fim: string;
  lembrete_minutos: number;
  local: string | null;
  avisos: string[];
};

export type StatusProposta = 'pendente' | 'aprovada' | 'recusada';

export type Proposta = {
  id: string;
  tipo: 'criar_eventos';
  eventos: EventoProposto[];
  status: StatusProposta;
};

export type RespostaAlterMe = {
  texto: string;
  proposta: Proposta | null;
};

export class ErroApi extends Error {
  constructor(
    message: string,
    public readonly status?: number,
  ) {
    super(message);
  }
}

// O LLM pode levar alguns segundos para responder.
const TEMPO_LIMITE_MS = 45000;

async function chamar(config: ConfigApi, caminho: string, corpo?: unknown): Promise<RespostaAlterMe> {
  const controle = new AbortController();
  const timer = setTimeout(() => controle.abort(), TEMPO_LIMITE_MS);

  try {
    const resposta = await fetch(`${config.url}${caminho}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${config.token}`,
      },
      body: corpo === undefined ? undefined : JSON.stringify(corpo),
      signal: controle.signal,
    });

    if (resposta.status === 401) {
      throw new ErroApi('Token inválido. Confira nas configurações.', 401);
    }
    if (!resposta.ok) {
      const detalhe = await lerDetalhe(resposta);
      throw new ErroApi(detalhe ?? `O servidor respondeu com erro ${resposta.status}.`, resposta.status);
    }
    return (await resposta.json()) as RespostaAlterMe;
  } catch (erro) {
    if (erro instanceof ErroApi) throw erro;
    const motivo = erro instanceof Error ? erro.message : String(erro);
    throw new ErroApi(
      `Não consegui falar com o servidor em ${config.url || '(URL vazia)'}. ` +
        `Ele está ligado e na mesma rede? (${motivo})`,
    );
  } finally {
    clearTimeout(timer);
  }
}

async function lerDetalhe(resposta: Response): Promise<string | null> {
  try {
    const json = (await resposta.json()) as { detail?: unknown };
    return typeof json.detail === 'string' ? json.detail : null;
  } catch {
    return null;
  }
}

export function enviarMensagem(config: ConfigApi, texto: string) {
  return chamar(config, '/v1/mensagens', { texto });
}

export function aprovarProposta(config: ConfigApi, id: string) {
  return chamar(config, `/v1/propostas/${encodeURIComponent(id)}/aprovar`);
}

export function recusarProposta(config: ConfigApi, id: string) {
  return chamar(config, `/v1/propostas/${encodeURIComponent(id)}/recusar`);
}
