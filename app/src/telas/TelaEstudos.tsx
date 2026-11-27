import { useCallback } from 'react';
import { ActivityIndicator, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';

import { type Avatar, buscarEstudos } from '../api';
import type { ConfigApi } from '../config';
import { formatarDia, formatarHora, horas } from '../datas';
import { IconePixel } from '../pixel/icones';
import { Mascote } from '../pixel/Mascote';
import { PixelBox } from '../pixel/PixelBox';
import { Aviso, BarraSegmentos, BotaoPixel, Cabecalho, Rotulo, TextoPixel } from '../pixel/ui';
import { cores, fontes } from '../tema';
import { useDados } from '../useDados';

type Props = { config: ConfigApi; avatar: Avatar; aoMontarSemana: (texto: string) => void };

const CORES_META = [cores.ambar, cores.ciano, cores.magenta, cores.lima];

export function TelaEstudos({ config, avatar, aoMontarSemana }: Props) {
  const buscar = useCallback(() => buscarEstudos(config), [config]);
  const { dados, erro, atualizando, recarregar } = useDados(buscar, 'Não consegui carregar os estudos.');

  if (!dados && !erro) {
    return (
      <View style={estilos.centro}>
        <ActivityIndicator color={cores.ambar} />
      </View>
    );
  }
  const j = dados?.jogador;

  return (
    <ScrollView
      style={estilos.container}
      contentContainerStyle={estilos.conteudo}
      refreshControl={
        <RefreshControl refreshing={atualizando} onRefresh={recarregar} tintColor={cores.ambar} />
      }
    >
      <Cabecalho titulo="XP ESTUDOS" />
      <View style={estilos.miolo}>
        {erro ? <Aviso texto={erro} erro /> : null}

        {j && (
          <PixelBox cor={cores.hero} style={estilos.nivel}>
            <View style={estilos.nivelTopo}>
              <Mascote avatar={avatar} tamanho={64} />
              <View style={estilos.nivelTextos}>
                <TextoPixel tamanho={8} cor={cores.textoSuave}>
                  {avatar.nome.toUpperCase()}
                </TextoPixel>
                <TextoPixel tamanho={20} cor={cores.ambar}>
                  LV {j.nivel}
                </TextoPixel>
                <Text style={estilos.xpTexto}>
                  {j.xp_no_nivel} / {j.xp_proximo} XP pro próximo nível
                </Text>
              </View>
            </View>
            <BarraSegmentos fracao={j.xp_no_nivel / j.xp_proximo} cor={cores.ambar} altura={12} />
            <View style={estilos.stats}>
              <PixelBox cor={cores.cartaoForte} style={estilos.stat}>
                <IconePixel nome="fogo" cor={cores.ambar} fundo={cores.cartaoForte} tamanho={18} />
                <Text style={estilos.statValor}>{j.sequencia_dias}</Text>
                <Text style={estilos.statRotulo}>
                  dia{j.sequencia_dias === 1 ? '' : 's'} seguido{j.sequencia_dias === 1 ? '' : 's'}
                </Text>
              </PixelBox>
              <PixelBox cor={cores.cartaoForte} style={estilos.stat}>
                <IconePixel nome="xp" cor={cores.ciano} tamanho={18} />
                <Text style={estilos.statValor}>{horas(j.minutos_estudados)}</Text>
                <Text style={estilos.statRotulo}>estudadas</Text>
              </PixelBox>
              <PixelBox cor={cores.cartaoForte} style={estilos.stat}>
                <IconePixel nome="missao" cor={cores.lima} tamanho={18} />
                <Text style={estilos.statValor}>{j.tarefas_concluidas}</Text>
                <Text style={estilos.statRotulo}>missões</Text>
              </PixelBox>
            </View>
            {!j.estudou_hoje && j.sequencia_dias > 0 ? (
              <Text style={estilos.lembrete}>Estuda hoje pra não perder a sequência!</Text>
            ) : null}
          </PixelBox>
        )}

        <Rotulo>METAS DA SEMANA</Rotulo>
        {dados && dados.progresso.length === 0 ? (
          <Aviso texto="Sem metas ainda. No chat: “quero estudar AZ-900 4h por semana”." />
        ) : (
          dados?.progresso.map((p, i) => {
            const cor = CORES_META[i % CORES_META.length];
            const fracao = p.minutos_alvo ? p.minutos_semana / p.minutos_alvo : 0;
            return (
              <PixelBox key={p.meta.id} cor={cores.cartao} style={estilos.meta}>
                <View style={estilos.metaLinha}>
                  <Text style={estilos.metaNome}>{p.meta.titulo}</Text>
                  <Text style={[estilos.metaHoras, { color: cor }]}>
                    {horas(p.minutos_semana)}/{horas(p.minutos_alvo)}
                  </Text>
                </View>
                <BarraSegmentos fracao={fracao} cor={cor} segmentos={10} />
                {fracao >= 1 ? <Text style={[estilos.metaFeita, { color: cor }]}>✓ meta batida</Text> : null}
              </PixelBox>
            );
          })
        )}

        {dados && dados.sugestoes.length > 0 && (
          <>
            <Rotulo>BLOCOS SUGERIDOS</Rotulo>
            {dados.sugestoes.map((b) => (
              <PixelBox key={b.inicio} cor={cores.cartao} style={estilos.bloco}>
                <Text style={estilos.blocoHora}>{formatarHora(b.inicio)}</Text>
                <View style={estilos.blocoTextos}>
                  <Text style={estilos.blocoNome}>{b.titulo.replace('📚 ', '')}</Text>
                  <Text style={estilos.blocoDia}>
                    {formatarDia(b.inicio)} · até {formatarHora(b.fim)}
                  </Text>
                </View>
              </PixelBox>
            ))}
          </>
        )}
        {dados?.aviso ? <Aviso texto={dados.aviso} /> : null}

        {dados && dados.progresso.length > 0 && (
          <BotaoPixel
            rotulo="MONTAR MINHA SEMANA"
            cor={cores.ambar}
            style={estilos.botao}
            aoTocar={() => aoMontarSemana('Monta meus blocos de estudo da semana')}
          />
        )}
      </View>
    </ScrollView>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  conteudo: { paddingBottom: 24 },
  centro: { flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: cores.fundo },
  miolo: { paddingHorizontal: 16, gap: 10 },
  nivel: { padding: 16, gap: 14 },
  nivelTopo: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  nivelTextos: { flex: 1, gap: 6 },
  xpTexto: { fontFamily: fontes.texto, fontSize: 13, color: cores.textoSuave },
  stats: { flexDirection: 'row', gap: 8 },
  stat: { flex: 1, alignItems: 'center', paddingVertical: 10, gap: 2 },
  statValor: { fontFamily: fontes.digital, fontSize: 28, color: cores.texto, lineHeight: 30 },
  statRotulo: { fontFamily: fontes.texto, fontSize: 11, color: cores.textoSuave },
  lembrete: { fontFamily: fontes.textoMedio, fontSize: 13, color: cores.ambar },
  meta: { padding: 14, gap: 10 },
  metaLinha: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 8 },
  metaNome: { fontFamily: fontes.textoForte, fontSize: 15, color: cores.texto, flex: 1 },
  metaHoras: { fontFamily: fontes.digital, fontSize: 24 },
  metaFeita: { fontFamily: fontes.textoMedio, fontSize: 12 },
  bloco: { flexDirection: 'row', alignItems: 'center', gap: 14, paddingHorizontal: 14, paddingVertical: 12 },
  blocoHora: { fontFamily: fontes.digital, fontSize: 28, color: cores.ambar, width: 62 },
  blocoTextos: { flex: 1, gap: 2 },
  blocoNome: { fontFamily: fontes.textoMedio, fontSize: 15, color: cores.texto },
  blocoDia: { fontFamily: fontes.texto, fontSize: 12, color: cores.textoSuave },
  botao: { marginTop: 6 },
});
