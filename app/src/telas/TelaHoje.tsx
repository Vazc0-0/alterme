import { useCallback, useState } from 'react';
import { ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';

import { type Avatar, buscarHoje, concluirTarefa, ErroApi, type Hoje } from '../api';
import { LinhaTarefa } from '../componentes/LinhaTarefa';
import type { ConfigApi } from '../config';
import { type Aba } from '../navegacao';
import { diaCurto, formatarHora, horas } from '../datas';
import { IconePixel, type NomeIcone } from '../pixel/icones';
import { Mascote } from '../pixel/Mascote';
import { PixelBox } from '../pixel/PixelBox';
import { Skyline } from '../pixel/Skyline';
import { Aviso, Cabecalho, Rotulo, SeloNivel, TextoPixel } from '../pixel/ui';
import { cores, fontes } from '../tema';
import { useDados } from '../useDados';

type Props = { config: ConfigApi; avatar: Avatar; irPara: (aba: Aba) => void };

type Item = { hora: string; titulo: string; detalhe: string; cor: string };

/** Compromissos que ainda não acabaram + aulas de hoje, por horário. */
function proximos(d: Hoje): Item[] {
  const agora = new Date();
  const hhmm = `${String(agora.getHours()).padStart(2, '0')}:${String(agora.getMinutes()).padStart(2, '0')}`;
  const itens: Item[] = [
    ...d.eventos
      .filter((e) => formatarHora(e.fim) >= hhmm)
      .map((e) => ({
        hora: formatarHora(e.inicio),
        titulo: e.titulo,
        detalhe: `até ${formatarHora(e.fim)}`,
        cor: cores.ciano,
      })),
    ...d.aulas.map((a) => ({
      hora: a.inicio,
      titulo: a.disciplina,
      detalhe: `até ${a.fim}${a.local ? ` · ${a.local}` : ''} · aula`,
      cor: cores.magenta,
    })),
  ];
  return itens.sort((a, b) => a.hora.localeCompare(b.hora));
}

export function TelaHoje({ config, avatar, irPara }: Props) {
  const buscar = useCallback(() => buscarHoje(config), [config]);
  const { dados, setDados, erro, setErro, atualizando, recarregar } = useDados(
    buscar,
    'Não consegui carregar o dia.',
  );
  const [concluindo, setConcluindo] = useState<number | null>(null);

  async function concluir(id: number) {
    if (concluindo !== null || !dados) return;
    setConcluindo(id);
    try {
      const feita = await concluirTarefa(config, id);
      // Mostra riscada com +20 XP por um instante e depois some
      setDados((d) => d && { ...d, tarefas: d.tarefas.map((t) => (t.id === id ? feita : t)) });
      setTimeout(() => recarregar(), 900);
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não consegui concluir a missão.');
    } finally {
      setConcluindo(null);
    }
  }

  if (!dados && !erro) {
    return (
      <View style={estilos.centro}>
        <ActivityIndicator color={cores.lima} />
      </View>
    );
  }

  const j = dados?.jogador;
  const pendentes = dados?.tarefas.filter((t) => t.status === 'pendente') ?? [];
  const atrasadas = pendentes.filter((t) => t.prazo && dados && t.prazo < dados.data);
  const feitoSemana = dados?.estudos.reduce((s, p) => s + p.minutos_semana, 0) ?? 0;
  const alvoSemana = dados?.estudos.reduce((s, p) => s + p.minutos_alvo, 0) ?? 0;
  const lista = dados ? proximos(dados) : [];
  const proxEvento = lista.find((i) => i.cor === cores.ciano);
  const proxAula = dados?.aulas[0];

  return (
    <ScrollView
      style={estilos.container}
      contentContainerStyle={estilos.conteudo}
      refreshControl={
        <RefreshControl refreshing={atualizando} onRefresh={recarregar} tintColor={cores.lima} />
      }
    >
      <Cabecalho
        titulo={dados ? diaCurto(dados.data) : 'HOJE'}
        direita={j ? <SeloNivel nivel={j.nivel} fracao={j.xp_no_nivel / j.xp_proximo} /> : null}
      />

      <View style={estilos.miolo}>
        <PixelBox cor={cores.hero} style={estilos.hero}>
          <View style={estilos.cidade} pointerEvents="none">
            <Skyline largura={358} altura={120} />
          </View>
          <View style={estilos.heroLinha}>
            <Mascote avatar={avatar} tamanho={80} />
            <PixelBox cor={cores.branco} style={estilos.balao}>
              <Text style={estilos.balaoTexto}>
                {dados?.resumo || 'Puxe para baixo para atualizar.'}
              </Text>
            </PixelBox>
          </View>
        </PixelBox>

        {erro ? <Aviso texto={erro} erro /> : null}
        {dados?.aviso ? <Aviso texto={`Agenda: ${dados.aviso}`} /> : null}

        {dados && (
          <View style={estilos.grade}>
            <Bloco
              cor={cores.ciano}
              icone="agenda"
              rotulo="AGENDA"
              valor={
                dados.eventos.length
                  ? `${dados.eventos.length} hoje${proxEvento ? ` · ${proxEvento.hora}` : ''}`
                  : 'livre'
              }
              aoTocar={() => irPara('chat')}
            />
            <Bloco
              cor={cores.magenta}
              icone="facul"
              rotulo="FACULDADE"
              valor={proxAula ? `${proxAula.disciplina} · ${proxAula.inicio}` : 'sem aula hoje'}
              aoTocar={() => irPara('facul')}
            />
            <Bloco
              cor={cores.lima}
              icone="missao"
              rotulo="MISSÕES"
              valor={
                pendentes.length
                  ? `${pendentes.length} aberta${pendentes.length > 1 ? 's' : ''}` +
                    (atrasadas.length ? ` · ${atrasadas.length} atrasada${atrasadas.length > 1 ? 's' : ''}` : '')
                  : 'tudo feito'
              }
            />
            <Bloco
              cor={cores.ambar}
              icone="xp"
              rotulo="XP ESTUDOS"
              valor={
                alvoSemana
                  ? `${horas(feitoSemana)} de ${horas(alvoSemana)} · ${Math.min(100, Math.round((feitoSemana / alvoSemana) * 100))}%`
                  : 'sem metas'
              }
              aoTocar={() => irPara('xp')}
            />
          </View>
        )}

        {lista.length > 0 && (
          <>
            <Rotulo>PRÓXIMOS</Rotulo>
            {lista.map((i, n) => (
              <PixelBox key={`${i.hora}-${n}`} cor={cores.cartao} style={estilos.item}>
                <Text style={[estilos.hora, { color: i.cor }]}>{i.hora}</Text>
                <View style={estilos.itemTextos}>
                  <Text style={estilos.itemTitulo}>{i.titulo}</Text>
                  <Text style={estilos.itemDetalhe}>{i.detalhe}</Text>
                </View>
              </PixelBox>
            ))}
          </>
        )}

        {dados && (
          <>
            <Rotulo>MISSÕES</Rotulo>
            {dados.tarefas.length === 0 ? (
              <Aviso texto="Nenhuma missão aberta. Me fala no chat o que precisa fazer." />
            ) : (
              dados.tarefas.map((t) => (
                <LinhaTarefa
                  key={t.id}
                  tarefa={t}
                  hoje={dados.data}
                  ocupado={concluindo === t.id}
                  aoConcluir={() => concluir(t.id)}
                />
              ))
            )}
          </>
        )}
      </View>
    </ScrollView>
  );
}

type BlocoProps = {
  cor: string;
  icone: NomeIcone;
  rotulo: string;
  valor: string;
  aoTocar?: () => void;
};

function Bloco({ cor, icone, rotulo, valor, aoTocar }: BlocoProps) {
  return (
    <Pressable
      onPress={aoTocar}
      disabled={!aoTocar}
      style={({ pressed }) => [estilos.blocoToque, pressed && { opacity: 0.85 }]}
      accessibilityRole={aoTocar ? 'button' : undefined}
      accessibilityLabel={`${rotulo}: ${valor}`}
    >
      <PixelBox cor={cor} style={estilos.bloco}>
        <IconePixel nome={icone} cor={cores.textoEscuro} fundo={cor} tamanho={24} />
        <TextoPixel tamanho={9} cor={cores.textoEscuro}>
          {rotulo}
        </TextoPixel>
        <Text style={estilos.blocoValor} numberOfLines={2}>
          {valor}
        </Text>
      </PixelBox>
    </Pressable>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  conteudo: { paddingBottom: 24 },
  centro: { flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: cores.fundo },
  miolo: { paddingHorizontal: 16, gap: 10 },
  hero: { minHeight: 200, overflow: 'hidden', justifyContent: 'flex-start' },
  cidade: { position: 'absolute', left: 0, right: 0, bottom: 0, alignItems: 'center' },
  heroLinha: { flexDirection: 'row', gap: 12, paddingHorizontal: 16, paddingTop: 18, paddingBottom: 60, alignItems: 'flex-start' },
  balao: { flex: 1, paddingHorizontal: 14, paddingVertical: 12 },
  balaoTexto: { fontFamily: fontes.textoMedio, fontSize: 14, lineHeight: 20, color: cores.sombra },
  grade: { flexDirection: 'row', flexWrap: 'wrap', gap: 10 },
  blocoToque: { width: '48.5%', flexGrow: 1 },
  bloco: { padding: 14, gap: 10, minHeight: 104 },
  blocoValor: { fontFamily: fontes.textoForte, fontSize: 15, color: cores.textoEscuro },
  item: { flexDirection: 'row', alignItems: 'center', gap: 14, paddingHorizontal: 14, paddingVertical: 12 },
  hora: { fontFamily: fontes.digital, fontSize: 28, width: 62 },
  itemTextos: { flex: 1, gap: 2 },
  itemTitulo: { fontFamily: fontes.textoMedio, fontSize: 15, color: cores.texto },
  itemDetalhe: { fontFamily: fontes.texto, fontSize: 12, color: cores.textoSuave },
});
