import type { ConfigApi } from './config';

export type RespostaAlterMe = {
  texto: string;
};

export class ErroApi extends Error {
  constructor(
    message: string,
    public readonly status?: number,
  ) {
    super(message);
  }
}

const TEMPO_LIMITE_MS = 15000;

export async function enviarMensagem(config: ConfigApi, texto: string): Promise<RespostaAlterMe> {
  const controle = new AbortController();
  const timer = setTimeout(() => controle.abort(), TEMPO_LIMITE_MS);

  try {
    const resposta = await fetch(`${config.url}/v1/mensagens`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${config.token}`,
      },
      body: JSON.stringify({ texto }),
      signal: controle.signal,
    });

    if (resposta.status === 401) {
      throw new ErroApi('Token inválido. Confira nas configurações.', 401);
    }
    if (!resposta.ok) {
      throw new ErroApi(`O servidor respondeu com erro ${resposta.status}.`, resposta.status);
    }
    return (await resposta.json()) as RespostaAlterMe;
  } catch (erro) {
    if (erro instanceof ErroApi) throw erro;
    throw new ErroApi('Não consegui falar com o servidor. Ele está ligado e na mesma rede?');
  } finally {
    clearTimeout(timer);
  }
}
