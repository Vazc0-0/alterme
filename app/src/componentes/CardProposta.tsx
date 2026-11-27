import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import type { Proposta } from '../api';
import { formatarHora, formatarIntervalo } from '../datas';
import { cores } from '../tema';

const DIAS_LONGOS = ['domingo', 'segunda', 'terça', 'quarta', 'quinta', 'sexta', 'sábado'];

function textoRepeticao(inicio: string, ate?: string | null): string {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(inicio);
  const dia = m ? DIAS_LONGOS[new Date(+m[1], +m[2] - 1, +m[3]).getDay()] : '';
  const fim = ate ? ` até ${ate.slice(8, 10)}/${ate.slice(5, 7)}` : '';
  return `🔁 Toda ${dia}${fim}`;
}

type Props = {
  proposta: Proposta;
  ocupado: boolean;
  aoAprovar: () => void;
  aoRecusar: () => void;
};

export function CardProposta({ proposta, ocupado, aoAprovar, aoRecusar }: Props) {
  const pendente = proposta.status === 'pendente';
  const plural = proposta.eventos.length > 1;

  return (
    <View style={estilos.card}>
      <Text style={estilos.titulo}>
        {plural ? `${proposta.eventos.length} eventos` : '1 evento'} para a agenda
      </Text>

      {proposta.eventos.map((evento, i) => (
        <View key={`${evento.inicio}-${i}`} style={[estilos.evento, i > 0 && estilos.separador]}>
          <Text style={estilos.eventoTitulo}>{evento.titulo}</Text>
          <Text style={estilos.eventoQuando}>
            {evento.recorrencia
              ? `${formatarHora(evento.inicio)}–${formatarHora(evento.fim)} · a partir de ${formatarIntervalo(evento.inicio, evento.inicio).split(' · ')[0]}`
              : formatarIntervalo(evento.inicio, evento.fim)}
          </Text>
          {evento.recorrencia ? (
            <Text style={estilos.detalhe}>{textoRepeticao(evento.inicio, evento.repete_ate)}</Text>
          ) : null}
          {evento.local ? <Text style={estilos.detalhe}>📍 {evento.local}</Text> : null}
          <Text style={estilos.detalhe}>🔔 {evento.lembrete_minutos} min antes</Text>
          {evento.avisos.map((aviso) => (
            <Text key={aviso} style={estilos.aviso}>
              ⚠️ {aviso}
            </Text>
          ))}
        </View>
      ))}

      {pendente ? (
        <View style={estilos.botoes}>
          <Pressable
            onPress={aoRecusar}
            disabled={ocupado}
            style={({ pressed }) => [estilos.botao, estilos.recusar, pressed && estilos.pressionado]}
            accessibilityRole="button"
            accessibilityLabel="Recusar proposta"
          >
            <Text style={estilos.recusarTexto}>Recusar</Text>
          </Pressable>
          <Pressable
            onPress={aoAprovar}
            disabled={ocupado}
            style={({ pressed }) => [estilos.botao, estilos.aprovar, pressed && estilos.pressionado]}
            accessibilityRole="button"
            accessibilityLabel="Aprovar e criar na agenda"
          >
            {ocupado ? (
              <ActivityIndicator color={cores.textoPrimaria} size="small" />
            ) : (
              <Text style={estilos.aprovarTexto}>Aprovar</Text>
            )}
          </Pressable>
        </View>
      ) : (
        <Text
          style={[
            estilos.status,
            proposta.status === 'aprovada' ? estilos.statusAprovada : estilos.statusRecusada,
          ]}
        >
          {proposta.status === 'aprovada' ? '✅ Na sua agenda' : 'Descartada'}
        </Text>
      )}
    </View>
  );
}

const estilos = StyleSheet.create({
  card: {
    alignSelf: 'flex-start',
    width: '88%',
    maxWidth: 420,
    padding: 14,
    borderRadius: 16,
    backgroundColor: cores.superficie,
    borderWidth: 1,
    borderColor: cores.borda,
    gap: 8,
  },
  titulo: { fontSize: 13, fontWeight: '700', color: cores.primaria, textTransform: 'uppercase' },
  evento: { gap: 2, paddingVertical: 4 },
  separador: { borderTopWidth: 1, borderTopColor: cores.borda, paddingTop: 10 },
  eventoTitulo: { fontSize: 16, fontWeight: '600', color: cores.texto },
  eventoQuando: { fontSize: 15, color: cores.texto },
  detalhe: { fontSize: 13, color: cores.textoSuave },
  aviso: {
    marginTop: 4,
    fontSize: 13,
    color: cores.aviso,
    backgroundColor: cores.fundoAviso,
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 8,
    overflow: 'hidden',
  },
  botoes: { flexDirection: 'row', gap: 8, marginTop: 4 },
  botao: { flex: 1, height: 42, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  recusar: { backgroundColor: cores.fundo, borderWidth: 1, borderColor: cores.borda },
  recusarTexto: { color: cores.texto, fontWeight: '600', fontSize: 15 },
  aprovar: { backgroundColor: cores.primaria },
  aprovarTexto: { color: cores.textoPrimaria, fontWeight: '600', fontSize: 15 },
  pressionado: { opacity: 0.8 },
  status: {
    alignSelf: 'flex-start',
    fontSize: 13,
    fontWeight: '600',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 999,
    overflow: 'hidden',
  },
  statusAprovada: { color: cores.sucesso, backgroundColor: cores.fundoSucesso },
  statusRecusada: { color: cores.textoSuave, backgroundColor: cores.fundo },
});
