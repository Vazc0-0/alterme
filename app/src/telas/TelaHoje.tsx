import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';

import { buscarHoje, concluirTarefa, ErroApi, type Hoje } from '../api';
import { LinhaTarefa } from '../componentes/LinhaTarefa';
import type { ConfigApi } from '../config';
import { formatarDia, formatarHora, formatarPrazo } from '../datas';
import { cores } from '../tema';

const NOME_AVALIACAO: Record<string, string> = {
  prova: '📝 Prova',
  trabalho: '📄 Trabalho',
  entrega: '📤 Entrega',
  seminario: '🎤 Seminário',
  outro: '📌 Avaliação',
};

export function TelaHoje({ config }: { config: ConfigApi }) {
  const [dados, setDados] = useState<Hoje | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [atualizando, setAtualizando] = useState(false);
  const [concluindo, setConcluindo] = useState<number | null>(null);

  const carregar = useCallback(async () => {
    setAtualizando(true);
    try {
      setDados(await buscarHoje(config));
      setErro(null);
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não consegui carregar o dia.');
    } finally {
      setAtualizando(false);
    }
  }, [config]);

  // Carga inicial (o "puxar para atualizar" usa `carregar`)
  useEffect(() => {
    let ativo = true;
    buscarHoje(config)
      .then((d) => ativo && setDados(d))
      .catch((e) => ativo && setErro(e instanceof ErroApi ? e.message : 'Não consegui carregar o dia.'));
    return () => {
      ativo = false;
    };
  }, [config]);

  async function concluir(id: number) {
    if (concluindo !== null || !dados) return;
    setConcluindo(id);
    try {
      const feita = await concluirTarefa(config, id);
      // Mostra riscada por um instante e depois some da lista
      setDados((d) => d && { ...d, tarefas: d.tarefas.map((t) => (t.id === id ? feita : t)) });
      setTimeout(() => {
        setDados((d) => d && { ...d, tarefas: d.tarefas.filter((t) => t.id !== id) });
      }, 700);
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não consegui concluir a tarefa.');
    } finally {
      setConcluindo(null);
    }
  }

  if (!dados && !erro) {
    return (
      <View style={estilos.centro}>
        <ActivityIndicator color={cores.primaria} />
      </View>
    );
  }

  const pendentes = dados?.tarefas.filter((t) => t.status === 'pendente').length ?? 0;

  return (
    <ScrollView
      style={estilos.container}
      contentContainerStyle={estilos.conteudo}
      refreshControl={<RefreshControl refreshing={atualizando} onRefresh={carregar} />}
    >
      {dados && (
        <Text style={estilos.data}>{formatarDia(`${dados.data}T00:00`)}</Text>
      )}
      {erro && <Text style={estilos.erro}>{erro}</Text>}
      {dados?.resumo ? (
        <View style={estilos.resumo}>
          <Text style={estilos.resumoTexto}>{dados.resumo}</Text>
        </View>
      ) : null}

      <View style={estilos.secao}>
        <Text style={estilos.secaoTitulo}>Agenda</Text>
        {dados?.aviso && <Text style={estilos.aviso}>⚠️ {dados.aviso}</Text>}
        {dados && dados.eventos.length === 0 && !dados.aviso && (
          <Text style={estilos.vazio}>Nada na agenda hoje.</Text>
        )}
        {dados?.eventos.map((e, i) => (
          <View key={`${e.inicio}-${i}`} style={estilos.evento}>
            <Text style={estilos.eventoHora}>{formatarHora(e.inicio)}</Text>
            <View style={estilos.eventoTextos}>
              <Text style={estilos.eventoTitulo}>{e.titulo}</Text>
              <Text style={estilos.eventoFim}>até {formatarHora(e.fim)}</Text>
            </View>
          </View>
        ))}
      </View>

      {dados && (dados.aulas.length > 0 || dados.avaliacoes.length > 0) && (
        <View style={estilos.secao}>
          <Text style={estilos.secaoTitulo}>Faculdade</Text>
          {dados.aulas.map((a) => (
            <View key={`aula-${a.id}`} style={estilos.evento}>
              <Text style={estilos.eventoHora}>{a.inicio}</Text>
              <View style={estilos.eventoTextos}>
                <Text style={estilos.eventoTitulo}>🎓 {a.disciplina}</Text>
                <Text style={estilos.eventoFim}>
                  até {a.fim}
                  {a.local ? ` · ${a.local}` : ''}
                </Text>
              </View>
            </View>
          ))}
          {dados.avaliacoes.map((av) => {
            const quando = formatarPrazo(av.data, dados.data);
            return (
              <View key={`av-${av.id}`} style={estilos.avaliacao}>
                <Text style={estilos.eventoTitulo}>
                  {NOME_AVALIACAO[av.tipo] ?? av.tipo} de {av.disciplina}
                </Text>
                <Text style={[estilos.eventoFim, quando.texto === 'hoje' && estilos.urgente]}>
                  {quando.texto}
                  {av.hora ? ` · ${av.hora}` : ''}
                </Text>
              </View>
            );
          })}
        </View>
      )}

      <View style={estilos.secao}>
        <Text style={estilos.secaoTitulo}>
          Tarefas {pendentes > 0 ? `· ${pendentes} pendente${pendentes > 1 ? 's' : ''}` : ''}
        </Text>
        {dados && dados.tarefas.length === 0 && (
          <Text style={estilos.vazio}>Nenhuma tarefa pendente. 🎉</Text>
        )}
        {dados?.tarefas.map((t) => (
          <LinhaTarefa
            key={t.id}
            tarefa={t}
            hoje={dados.data}
            ocupado={concluindo === t.id}
            aoConcluir={() => concluir(t.id)}
          />
        ))}
      </View>

      {dados && dados.estudos.length > 0 && (
        <View style={estilos.secao}>
          <Text style={estilos.secaoTitulo}>Estudos da semana</Text>
          {dados.estudos.map((p) => {
            const fracao = p.minutos_alvo ? Math.min(1, p.minutos_semana / p.minutos_alvo) : 0;
            const horas = (min: number) => `${Math.floor(min / 60)}h${String(min % 60).padStart(2, '0')}`;
            return (
              <View key={`meta-${p.meta.id}`} style={estilos.meta}>
                <View style={estilos.metaLinha}>
                  <Text style={estilos.eventoTitulo}>📚 {p.meta.titulo}</Text>
                  <Text style={estilos.eventoFim}>
                    {horas(p.minutos_semana)} / {horas(p.minutos_alvo)}
                    {fracao >= 1 ? ' ✅' : ''}
                  </Text>
                </View>
                <View style={estilos.barra}>
                  <View style={[estilos.barraCheia, { width: `${fracao * 100}%` }]} />
                </View>
              </View>
            );
          })}
        </View>
      )}

      <Text style={estilos.dica}>Puxe para baixo para atualizar.</Text>
    </ScrollView>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  conteudo: { padding: 16, gap: 16 },
  centro: { flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: cores.fundo },
  data: { fontSize: 24, fontWeight: '700', color: cores.texto, textTransform: 'capitalize' },
  erro: {
    color: cores.erro,
    backgroundColor: cores.fundoErro,
    padding: 10,
    borderRadius: 10,
    overflow: 'hidden',
  },
  secao: {
    backgroundColor: cores.superficie,
    borderRadius: 16,
    borderWidth: 1,
    borderColor: cores.borda,
    paddingHorizontal: 14,
    paddingVertical: 12,
    gap: 4,
  },
  secaoTitulo: {
    fontSize: 13,
    fontWeight: '700',
    color: cores.primaria,
    textTransform: 'uppercase',
    marginBottom: 4,
  },
  vazio: { color: cores.textoSuave, fontSize: 15, paddingVertical: 4 },
  aviso: {
    fontSize: 13,
    color: cores.aviso,
    backgroundColor: cores.fundoAviso,
    padding: 8,
    borderRadius: 8,
    overflow: 'hidden',
  },
  evento: { flexDirection: 'row', gap: 12, paddingVertical: 8 },
  eventoHora: { width: 48, fontSize: 15, fontWeight: '700', color: cores.primaria },
  eventoTextos: { flex: 1 },
  eventoTitulo: { fontSize: 16, color: cores.texto },
  eventoFim: { fontSize: 13, color: cores.textoSuave },
  avaliacao: { paddingVertical: 8, paddingLeft: 60 },
  resumo: {
    backgroundColor: cores.primaria,
    borderRadius: 16,
    padding: 16,
  },
  resumoTexto: { color: cores.textoPrimaria, fontSize: 16, lineHeight: 23 },
  meta: { paddingVertical: 8, gap: 6 },
  metaLinha: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'baseline' },
  barra: { height: 8, borderRadius: 4, backgroundColor: cores.primariaSuave, overflow: 'hidden' },
  barraCheia: { height: 8, borderRadius: 4, backgroundColor: cores.primaria },
  urgente: { color: cores.erro, fontWeight: '700' },
  dica: { textAlign: 'center', fontSize: 12, color: cores.textoSuave },
});
