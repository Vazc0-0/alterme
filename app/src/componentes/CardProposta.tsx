import { StyleSheet, Text, View } from 'react-native';

import type { Proposta } from '../api';
import { formatarHora } from '../datas';
import { PixelBox } from '../pixel/PixelBox';
import { BotaoPixel, TextoPixel } from '../pixel/ui';
import { cores, fontes } from '../tema';

const DIAS = ['DOM', 'SEG', 'TER', 'QUA', 'QUI', 'SEX', 'SÁB'];
const DIAS_LONGOS = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'];

function dataDe(iso: string) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!m) return { semana: '', dia: '', longo: '' };
  const d = new Date(+m[1], +m[2] - 1, +m[3]).getDay();
  return { semana: DIAS[d], dia: m[3], longo: DIAS_LONGOS[d] };
}

type Props = {
  proposta: Proposta;
  ocupado: boolean;
  aoAprovar: () => void;
  aoRecusar: () => void;
};

/** "EVENTO PRA AGENDA": o que o agente quer criar, esperando aprovação. */
export function CardProposta({ proposta, ocupado, aoAprovar, aoRecusar }: Props) {
  const pendente = proposta.status === 'pendente';
  const n = proposta.eventos.length;

  return (
    <PixelBox cor={cores.cartao} borda={cores.ciano} style={estilos.card}>
      <TextoPixel tamanho={9} cor={cores.ciano}>
        {n > 1 ? `${n} EVENTOS PRA AGENDA` : 'EVENTO PRA AGENDA'}
      </TextoPixel>

      {proposta.eventos.map((evento, i) => {
        const d = dataDe(evento.inicio);
        const ate = evento.repete_ate ? ` até ${evento.repete_ate.slice(8, 10)}/${evento.repete_ate.slice(5, 7)}` : '';
        return (
          <View key={`${evento.inicio}-${i}`} style={estilos.evento}>
            <PixelBox cor={cores.cartaoForte} style={estilos.data}>
              <TextoPixel tamanho={8} cor={cores.ciano}>
                {d.semana}
              </TextoPixel>
              <Text style={estilos.dia}>{d.dia}</Text>
            </PixelBox>
            <View style={estilos.textos}>
              <Text style={estilos.titulo}>{evento.titulo}</Text>
              <Text style={estilos.quando}>
                {formatarHora(evento.inicio)}–{formatarHora(evento.fim)} · lembrete {evento.lembrete_minutos} min
              </Text>
              {evento.recorrencia ? (
                <Text style={estilos.detalhe}>repete toda {d.longo}{ate}</Text>
              ) : null}
              {evento.local ? <Text style={estilos.detalhe}>{evento.local}</Text> : null}
              {evento.avisos.map((aviso) => (
                <Text key={aviso} style={estilos.aviso}>
                  ! {aviso}
                </Text>
              ))}
            </View>
          </View>
        );
      })}

      {pendente ? (
        <View style={estilos.botoes}>
          <BotaoPixel
            rotulo="RECUSAR"
            aoTocar={aoRecusar}
            desativado={ocupado}
            cor={cores.cartao}
            borda={cores.textoSuave}
            corTexto={cores.textoSuave}
            style={estilos.botao}
            rotuloAcessivel="Recusar proposta"
          />
          <BotaoPixel
            rotulo="APROVAR"
            aoTocar={aoAprovar}
            carregando={ocupado}
            style={estilos.botao}
            rotuloAcessivel="Aprovar e criar na agenda"
          />
        </View>
      ) : (
        <TextoPixel tamanho={9} cor={proposta.status === 'aprovada' ? cores.lima : cores.textoSuave}>
          {proposta.status === 'aprovada' ? 'NA SUA AGENDA!' : 'DESCARTADO'}
        </TextoPixel>
      )}
    </PixelBox>
  );
}

const estilos = StyleSheet.create({
  card: { alignSelf: 'flex-start', width: '90%', maxWidth: 440, padding: 14, gap: 12 },
  evento: { flexDirection: 'row', gap: 12, alignItems: 'flex-start' },
  data: { width: 56, paddingVertical: 8, alignItems: 'center', gap: 2 },
  dia: { fontFamily: fontes.digital, fontSize: 30, color: cores.texto, lineHeight: 30 },
  textos: { flex: 1, gap: 3 },
  titulo: { fontFamily: fontes.textoForte, fontSize: 15, color: cores.texto },
  quando: { fontFamily: fontes.texto, fontSize: 13, color: cores.textoSuave },
  detalhe: { fontFamily: fontes.texto, fontSize: 12, color: cores.textoSuave },
  aviso: { fontFamily: fontes.textoMedio, fontSize: 12, color: cores.ambar },
  botoes: { flexDirection: 'row', gap: 10 },
  botao: { flex: 1 },
});
