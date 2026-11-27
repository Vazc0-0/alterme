import { useCallback } from 'react';
import { ActivityIndicator, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';

import { type Avaliacao, buscarFaculdade } from '../api';
import type { ConfigApi } from '../config';
import { diasEntre, formatarDia, hojeLocal } from '../datas';
import { IconePixel } from '../pixel/icones';
import { PixelBox } from '../pixel/PixelBox';
import { Aviso, Cabecalho, Rotulo, TextoPixel } from '../pixel/ui';
import { cores, fontes } from '../tema';
import { useDados } from '../useDados';

const DIAS = ['SEG', 'TER', 'QUA', 'QUI', 'SEX', 'SÁB', 'DOM'];

const NOME_TIPO: Record<string, string> = {
  prova: 'PROVA',
  trabalho: 'TRABALHO',
  entrega: 'ENTREGA',
  seminario: 'SEMINÁRIO',
  outro: 'AVALIAÇÃO',
};

export function TelaFaculdade({ config }: { config: ConfigApi }) {
  const buscar = useCallback(() => buscarFaculdade(config), [config]);
  const { dados, erro, atualizando, recarregar } = useDados(buscar, 'Não consegui carregar a faculdade.');
  const hoje = hojeLocal();
  // 0 = segunda, como no backend
  const diaHoje = (new Date().getDay() + 6) % 7;

  if (!dados && !erro) {
    return (
      <View style={estilos.centro}>
        <ActivityIndicator color={cores.magenta} />
      </View>
    );
  }

  const aulas = dados?.aulas ?? [];
  const temFimDeSemana = aulas.some((a) => a.dia_semana >= 5);
  const dias = temFimDeSemana ? [0, 1, 2, 3, 4, 5, 6] : [0, 1, 2, 3, 4];

  return (
    <ScrollView
      style={estilos.container}
      contentContainerStyle={estilos.conteudo}
      refreshControl={
        <RefreshControl refreshing={atualizando} onRefresh={recarregar} tintColor={cores.magenta} />
      }
    >
      <Cabecalho titulo="FACULDADE" />
      <View style={estilos.miolo}>
        {erro ? <Aviso texto={erro} erro /> : null}

        <Rotulo>GRADE DA SEMANA</Rotulo>
        {aulas.length === 0 ? (
          <Aviso texto="Nenhuma aula na grade ainda. No chat: “GA segunda 19h às 20h40”." />
        ) : (
          <View style={estilos.grade}>
            {dias.map((d) => {
              const ehHoje = d === diaHoje;
              const doDia = aulas.filter((a) => a.dia_semana === d);
              return (
                <View key={d} style={estilos.coluna}>
                  <PixelBox cor={ehHoje ? cores.lima : cores.cartaoForte} style={estilos.diaTopo}>
                    <TextoPixel tamanho={7} cor={ehHoje ? cores.textoEscuro : cores.textoSuave}>
                      {DIAS[d]}
                    </TextoPixel>
                  </PixelBox>
                  {doDia.map((a) => (
                    <PixelBox
                      key={a.id}
                      cor={cores.cartao}
                      borda={ehHoje ? cores.lima : cores.magenta}
                      style={estilos.aula}
                    >
                      <Text style={estilos.aulaHora}>{a.inicio}</Text>
                      <Text style={estilos.aulaNome} numberOfLines={3}>
                        {a.disciplina}
                      </Text>
                    </PixelBox>
                  ))}
                </View>
              );
            })}
          </View>
        )}

        <Rotulo>PRÓXIMOS CHEFÕES</Rotulo>
        {dados && dados.avaliacoes.length === 0 ? (
          <Aviso texto="Nenhuma prova ou trabalho marcado. Me conta no chat quando tiver." />
        ) : (
          dados?.avaliacoes.map((av) => <Chefao key={av.id} av={av} hoje={hoje} />)
        )}

        <PixelBox cor={cores.cartao} style={estilos.dica}>
          <Text style={estilos.dicaTexto}>
            <Text style={estilos.dicaForte}>Dica: </Text>
            quando você marca uma prova, eu crio uma missão de estudo pra ela. Concluiu a missão, o
            chefão fica marcado como preparado.
          </Text>
        </PixelBox>
      </View>
    </ScrollView>
  );
}

function Chefao({ av, hoje }: { av: Avaliacao; hoje: string }) {
  const dias = diasEntre(hoje, av.data);
  const cor = dias <= 1 ? cores.ambar : av.tipo === 'prova' ? cores.magenta : cores.ciano;
  const contagem = dias <= 0 ? 'HOJE' : dias === 1 ? 'AMANHÃ' : `${dias} DIAS`;
  const missao =
    av.missao_concluida === true
      ? { texto: 'missão de estudo feita ✓', cor: cores.lima }
      : av.missao_concluida === false
        ? { texto: 'missão de estudo pendente', cor: cores.ambar }
        : { texto: 'sem missão ligada', cor: cores.textoSuave };

  return (
    <PixelBox cor={cores.cartao} borda={cor} style={estilos.chefao}>
      <PixelBox cor={cor} style={estilos.chefaoIcone}>
        <IconePixel nome={av.tipo === 'prova' ? 'fantasma' : 'missao'} cor={cores.textoEscuro} fundo={cor} tamanho={28} />
      </PixelBox>
      <View style={estilos.chefaoTextos}>
        <TextoPixel tamanho={8} cor={cor}>
          {NOME_TIPO[av.tipo] ?? 'AVALIAÇÃO'}
        </TextoPixel>
        <Text style={estilos.chefaoNome}>{av.disciplina}</Text>
        <Text style={estilos.chefaoData}>
          {formatarDia(`${av.data}T00:00`)}
          {av.hora ? ` · ${av.hora}` : ''}
          {av.descricao ? ` · ${av.descricao}` : ''}
        </Text>
        <Text style={[estilos.chefaoMissao, { color: missao.cor }]}>{missao.texto}</Text>
      </View>
      <Text style={[estilos.contagem, { color: cor }]}>{contagem}</Text>
    </PixelBox>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  conteudo: { paddingBottom: 24 },
  centro: { flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: cores.fundo },
  miolo: { paddingHorizontal: 16, gap: 10 },
  grade: { flexDirection: 'row', gap: 5 },
  coluna: { flex: 1, gap: 5 },
  diaTopo: { alignItems: 'center', paddingVertical: 8 },
  aula: { paddingHorizontal: 5, paddingVertical: 8, gap: 2, minHeight: 70 },
  aulaHora: { fontFamily: fontes.digital, fontSize: 20, color: cores.texto, textAlign: 'center' },
  aulaNome: { fontFamily: fontes.textoMedio, fontSize: 11, color: cores.textoSuave, textAlign: 'center' },
  chefao: { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 14 },
  chefaoIcone: { width: 48, height: 48, alignItems: 'center', justifyContent: 'center' },
  chefaoTextos: { flex: 1, gap: 3 },
  chefaoNome: { fontFamily: fontes.textoForte, fontSize: 16, color: cores.texto },
  chefaoData: { fontFamily: fontes.texto, fontSize: 12, color: cores.textoSuave },
  chefaoMissao: { fontFamily: fontes.textoMedio, fontSize: 12 },
  contagem: { fontFamily: fontes.digital, fontSize: 28, textAlign: 'right', maxWidth: 84 },
  dica: { padding: 14, marginTop: 4 },
  dicaTexto: { fontFamily: fontes.texto, fontSize: 13, lineHeight: 19, color: cores.textoSuave },
  dicaForte: { fontFamily: fontes.textoForte, color: cores.ciano },
});
