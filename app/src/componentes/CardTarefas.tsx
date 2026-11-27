import { StyleSheet, Text, View } from 'react-native';

import type { TarefaAfetada } from '../api';
import { cores } from '../tema';
import { LinhaTarefa } from './LinhaTarefa';

export function CardTarefas({ itens }: { itens: TarefaAfetada[] }) {
  const criadas = itens.filter((i) => i.acao === 'criada');
  const concluidas = itens.filter((i) => i.acao === 'concluida');

  return (
    <View style={estilos.card}>
      {criadas.length > 0 && (
        <>
          <Text style={estilos.titulo}>
            {criadas.length === 1 ? 'Tarefa anotada' : `${criadas.length} tarefas anotadas`}
          </Text>
          {criadas.map((i) => (
            <LinhaTarefa key={`c-${i.tarefa.id}`} tarefa={i.tarefa} />
          ))}
        </>
      )}
      {concluidas.length > 0 && (
        <>
          <Text style={[estilos.titulo, criadas.length > 0 && estilos.separado]}>Concluída ✅</Text>
          {concluidas.map((i) => (
            <LinhaTarefa key={`f-${i.tarefa.id}`} tarefa={i.tarefa} />
          ))}
        </>
      )}
    </View>
  );
}

const estilos = StyleSheet.create({
  card: {
    alignSelf: 'flex-start',
    width: '88%',
    maxWidth: 420,
    paddingHorizontal: 14,
    paddingVertical: 10,
    borderRadius: 16,
    backgroundColor: cores.superficie,
    borderWidth: 1,
    borderColor: cores.borda,
  },
  titulo: { fontSize: 13, fontWeight: '700', color: cores.primaria, textTransform: 'uppercase' },
  separado: { marginTop: 8 },
});
