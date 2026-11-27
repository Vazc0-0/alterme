import { useCallback, useEffect, useState } from 'react';

import { ErroApi } from './api';

/** Carrega dados do servidor uma vez e oferece `recarregar` (puxar para atualizar). */
export function useDados<T>(buscar: () => Promise<T>, mensagemErro: string) {
  const [dados, setDados] = useState<T | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [atualizando, setAtualizando] = useState(false);

  const recarregar = useCallback(async () => {
    setAtualizando(true);
    try {
      setDados(await buscar());
      setErro(null);
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : mensagemErro);
    } finally {
      setAtualizando(false);
    }
  }, [buscar, mensagemErro]);

  useEffect(() => {
    let ativo = true;
    buscar()
      .then((d) => ativo && setDados(d))
      .catch((e) => ativo && setErro(e instanceof ErroApi ? e.message : mensagemErro));
    return () => {
      ativo = false;
    };
  }, [buscar, mensagemErro]);

  return { dados, setDados, erro, setErro, atualizando, recarregar };
}
