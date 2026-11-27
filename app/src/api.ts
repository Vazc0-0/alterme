import { Platform } from 'react-native';

import type { ConfigApi } from './config';

export type EventoProposto = {
  titulo: string;
  inicio: string; // ISO com fuso, ex.: 2026-11-28T10:00:00-03:00
  fim: string;
  lembrete_minutos: number;
  local: string | null;
  avisos: string[];
  recorrencia?: string | null;
  repete_ate?: string | null;
};

export type StatusProposta = 'pendente' | 'aprovada' | 'recusada';

export type Proposta = {
  id: string;
  tipo: 'criar_eventos';
  eventos: EventoProposto[];
  status: StatusProposta;
};

export type Tarefa = {
  id: number;
  titulo: string;
  categoria: string;
  prazo: string | null; // YYYY-MM-DD
  prioridade: 'baixa' | 'media' | 'alta';
  status: 'pendente' | 'concluida';
};

export type TarefaAfetada = {
  acao: 'criada' | 'concluida';
  tarefa: Tarefa;
};

export type RespostaAlterMe = {
  texto: string;
  proposta: Proposta | null;
  propostas?: Proposta[];
  tarefas: TarefaAfetada[];
  transcricao?: string | null;
  abas_alteradas?: number[];
};

export type EventoDoDia = {
  titulo: string;
  inicio: string;
  fim: string;
};

export type Aula = {
  id: number;
  disciplina: string;
  dia_semana: number;
  inicio: string;
  fim: string;
  local: string | null;
};

export type Avaliacao = {
  id: number;
  disciplina: string;
  tipo: string;
  data: string;
  hora: string | null;
  descricao: string | null;
  status: string;
  tarefa_id?: number | null;
  missao_concluida?: boolean | null;
};

export type ProgressoMeta = {
  meta: { id: number; titulo: string; horas_semana: number; prazo: string | null };
  minutos_semana: number;
  minutos_alvo: number;
};

export type Hoje = {
  data: string;
  eventos: EventoDoDia[];
  tarefas: Tarefa[];
  aulas: Aula[];
  avaliacoes: Avaliacao[];
  estudos: ProgressoMeta[];
  resumo: string;
  aviso: string | null;
  jogador?: Jogador | null;
};

export type Faculdade = { aulas: Aula[]; avaliacoes: Avaliacao[] };

export type CorNeon = 'roxo' | 'ciano' | 'magenta' | 'lima' | 'ambar' | 'grafite';

export type Avatar = {
  nome: string;
  capuz: CorNeon;
  rosto: 'visor' | 'olhos';
  cor_visor: 'ciano' | 'magenta' | 'lima' | 'ambar';
  pele: 'p1' | 'p2' | 'p3' | 'p4' | 'p5';
  roupa: CorNeon;
  acessorio: 'nenhum' | 'antena' | 'fone' | 'coroa';
};

export const AVATAR_PADRAO: Avatar = {
  nome: 'ALTER',
  capuz: 'magenta',
  rosto: 'visor',
  cor_visor: 'ciano',
  pele: 'p2',
  roupa: 'roxo',
  acessorio: 'antena',
};

export type Jogador = {
  nivel: number;
  xp_total: number;
  xp_no_nivel: number;
  xp_proximo: number;
  sequencia_dias: number;
  estudou_hoje: boolean;
  minutos_estudados: number;
  tarefas_concluidas: number;
};

export type Perfil = { avatar: Avatar; jogador: Jogador };

export const ICONES_ABA = [
  'estrela', 'carrinho', 'bola', 'livro', 'coracao', 'nota',
  'haltere', 'musica', 'controle', 'dinheiro', 'casa', 'aviao',
] as const;
export type IconeAba = (typeof ICONES_ABA)[number];
export type TipoAba = 'lista' | 'notas';

export type AbaUsuario = {
  id: number;
  nome: string;
  tipo: TipoAba;
  icone: IconeAba;
  cor: CorNeon;
  abertos: number;
};

export type ItemAba = { id: number; texto: string; feito: boolean };
export type AbaComItens = { aba: AbaUsuario; itens: ItemAba[] };
export type NovaAba = { nome: string; tipo: TipoAba; icone: IconeAba; cor: CorNeon };

export type BlocoSugerido = { titulo: string; inicio: string; fim: string };

export type PainelEstudos = {
  progresso: ProgressoMeta[];
  jogador: Jogador;
  sugestoes: BlocoSugerido[];
  aviso: string | null;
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

async function chamar<T = RespostaAlterMe>(
  config: ConfigApi,
  caminho: string,
  corpo?: unknown,
  metodo: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE' = 'POST',
): Promise<T> {
  const controle = new AbortController();
  const timer = setTimeout(() => controle.abort(), TEMPO_LIMITE_MS);

  try {
    const ehFormulario = typeof FormData !== 'undefined' && corpo instanceof FormData;
    const resposta = await fetch(`${config.url}${caminho}`, {
      method: metodo,
      headers: {
        // Com FormData, o fetch define o Content-Type (multipart) sozinho
        ...(ehFormulario || corpo === undefined ? {} : { 'Content-Type': 'application/json' }),
        Authorization: `Bearer ${config.token}`,
      },
      body: corpo === undefined ? undefined : ehFormulario ? corpo : JSON.stringify(corpo),
      signal: controle.signal,
    });

    if (resposta.status === 401) {
      throw new ErroApi('Token inválido. Confira nas configurações.', 401);
    }
    if (!resposta.ok) {
      const detalhe = await lerDetalhe(resposta);
      throw new ErroApi(detalhe ?? `O servidor respondeu com erro ${resposta.status}.`, resposta.status);
    }
    if (resposta.status === 204) return undefined as T;
    return (await resposta.json()) as T;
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

export function buscarHoje(config: ConfigApi) {
  return chamar<Hoje>(config, '/v1/hoje', undefined, 'GET');
}

export function concluirTarefa(config: ConfigApi, id: number) {
  return chamar<Tarefa>(config, `/v1/tarefas/${id}/concluir`);
}

/** Envia a gravação (URI local do arquivo) para o backend transcrever e processar. */
export async function enviarAudio(config: ConfigApi, uri: string): Promise<RespostaAlterMe> {
  const formulario = new FormData();
  if (Platform.OS === 'web') {
    // No navegador a gravação é um blob: URL; o FormData precisa do Blob em si
    const blob = await (await fetch(uri)).blob();
    formulario.append('arquivo', blob, `voz.${blob.type.includes('webm') ? 'webm' : 'm4a'}`);
  } else {
    // No celular, o React Native lê o arquivo a partir de { uri, name, type }
    const nome = uri.split('/').pop() || 'voz.m4a';
    const tipo = nome.endsWith('.3gp') ? 'audio/3gpp' : 'audio/mp4';
    formulario.append('arquivo', { uri, name: nome, type: tipo } as unknown as Blob);
  }
  return chamar(config, '/v1/audio', formulario);
}

export function buscarFaculdade(config: ConfigApi) {
  return chamar<Faculdade>(config, '/v1/faculdade', undefined, 'GET');
}

export function buscarEstudos(config: ConfigApi) {
  return chamar<PainelEstudos>(config, '/v1/estudos', undefined, 'GET');
}

export function buscarPerfil(config: ConfigApi) {
  return chamar<Perfil>(config, '/v1/perfil', undefined, 'GET');
}

export function salvarAvatar(config: ConfigApi, avatar: Avatar) {
  return chamar<Perfil>(config, '/v1/perfil/avatar', avatar, 'PUT');
}

export function listarAbas(config: ConfigApi) {
  return chamar<AbaUsuario[]>(config, '/v1/abas', undefined, 'GET');
}

export function criarAba(config: ConfigApi, nova: NovaAba) {
  return chamar<AbaUsuario>(config, '/v1/abas', nova);
}

export function editarAba(config: ConfigApi, id: number, edicao: Partial<Omit<NovaAba, 'tipo'>>) {
  return chamar<AbaUsuario>(config, `/v1/abas/${id}`, edicao, 'PATCH');
}

export function apagarAba(config: ConfigApi, id: number) {
  return chamar<void>(config, `/v1/abas/${id}`, undefined, 'DELETE');
}

export function buscarAba(config: ConfigApi, id: number) {
  return chamar<AbaComItens>(config, `/v1/abas/${id}`, undefined, 'GET');
}

export function adicionarItem(config: ConfigApi, abaId: number, texto: string) {
  return chamar<ItemAba>(config, `/v1/abas/${abaId}/itens`, { texto });
}

export function editarItem(
  config: ConfigApi,
  abaId: number,
  itemId: number,
  edicao: { texto?: string; feito?: boolean },
) {
  return chamar<ItemAba>(config, `/v1/abas/${abaId}/itens/${itemId}`, edicao, 'PATCH');
}

export function apagarItem(config: ConfigApi, abaId: number, itemId: number) {
  return chamar<void>(config, `/v1/abas/${abaId}/itens/${itemId}`, undefined, 'DELETE');
}

export function limparFeitos(config: ConfigApi, abaId: number) {
  return chamar<AbaComItens>(config, `/v1/abas/${abaId}/limpar`);
}
