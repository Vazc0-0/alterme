import { StyleSheet, View } from 'react-native';

import type { TarefaAfetada } from '../api';
import { PixelBox } from '../pixel/PixelBox';
import { TextoPixel } from '../pixel/ui';
import { cores } from '../tema';
import { LinhaTarefa } from './LinhaTarefa';

/** Cartão "+1 MISSÃO" que aparece no chat quando o agente anota ou conclui tarefas. */
export function CardTarefas({ itens }: { itens: TarefaAfetada[] }) {
  const criadas = itens.filter((i) => i.acao === 'criada');
  const concluidas = itens.filter((i) => i.acao === 'concluida');

  return (
    <PixelBox cor={cores.fundo} borda={cores.lima} style={estilos.card}>
      {criadas.length > 0 && (
        <View style={estilos.grupo}>
          <TextoPixel tamanho={9} cor={cores.lima}>
            +{criadas.length} {criadas.length === 1 ? 'MISSÃO' : 'MISSÕES'}
          </TextoPixel>
          {criadas.map((i) => (
            <LinhaTarefa key={`c-${i.tarefa.id}`} tarefa={i.tarefa} />
          ))}
        </View>
      )}
      {concluidas.length > 0 && (
        <View style={estilos.grupo}>
          <TextoPixel tamanho={9} cor={cores.lima}>
            MISSÃO CUMPRIDA
          </TextoPixel>
          {concluidas.map((i) => (
            <LinhaTarefa key={`f-${i.tarefa.id}`} tarefa={i.tarefa} />
          ))}
        </View>
      )}
    </PixelBox>
  );
}

const estilos = StyleSheet.create({
  card: { alignSelf: 'flex-start', width: '90%', maxWidth: 440, padding: 12, gap: 12 },
  grupo: { gap: 8 },
});
