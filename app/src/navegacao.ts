// Tipos e listas da navegação, compartilhados entre o App e as telas.

export type AbaFixa = 'chat' | 'hoje' | 'facul' | 'xp' | 'eu';
/** Abas fixas, abas do usuário ("u3") e o editor ("nova" ou "editar3"). */
export type Aba = AbaFixa | `u${number}` | 'nova' | `editar${number}`;

// Chat e Eu nunca somem; as outras fixas o usuário pode esconder
export const FIXAS_OCULTAVEIS: { id: AbaFixa; rotulo: string }[] = [
  { id: 'hoje', rotulo: 'HOJE' },
  { id: 'facul', rotulo: 'FACUL' },
  { id: 'xp', rotulo: 'XP' },
];
