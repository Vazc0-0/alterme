import { Pressable, StyleSheet, Text, View } from 'react-native';

import type { Tarefa } from '../api';
import { formatarPrazo, hojeLocal } from '../datas';
import { cores } from '../tema';

const ROTULO_CATEGORIA: Record<string, string> = {
  faculdade: '🎓 Faculdade',
  estudo: '📚 Estudo',
  trabalho: '💼 Trabalho',
  diaria: '🏠 Rotina',
  pessoal: '🙋 Pessoal',
};

type Props = {
  tarefa: Tarefa;
  hoje?: string;
  aoConcluir?: () => void;
  ocupado?: boolean;
};

export function LinhaTarefa({ tarefa, hoje = hojeLocal(), aoConcluir, ocupado }: Props) {
  const feita = tarefa.status === 'concluida';
  const prazo = tarefa.prazo ? formatarPrazo(tarefa.prazo, hoje) : null;

  return (
    <View style={estilos.linha}>
      <Pressable
        onPress={aoConcluir}
        disabled={!aoConcluir || feita || ocupado}
        style={[
          estilos.check,
          !aoConcluir && estilos.checkLeitura,
          feita && estilos.checkFeito,
          ocupado && estilos.checkOcupado,
        ]}
        accessibilityRole="checkbox"
        accessibilityState={{ checked: feita, disabled: !aoConcluir || feita }}
        accessibilityLabel={`Concluir ${tarefa.titulo}`}
        hitSlop={8}
      >
        {feita ? <Text style={estilos.checkMarca}>✓</Text> : null}
      </Pressable>
      <View style={estilos.textos}>
        <Text style={[estilos.titulo, feita && estilos.tituloFeito]}>{tarefa.titulo}</Text>
        <View style={estilos.meta}>
          <Text style={estilos.categoria}>
            {ROTULO_CATEGORIA[tarefa.categoria] ?? tarefa.categoria}
          </Text>
          {prazo ? (
            <Text style={[estilos.prazo, prazo.atrasada && estilos.prazoAtrasado]}>
              · {prazo.texto}
            </Text>
          ) : null}
          {tarefa.prioridade === 'alta' && !feita ? <Text style={estilos.alta}>· urgente</Text> : null}
        </View>
      </View>
    </View>
  );
}

const estilos = StyleSheet.create({
  linha: { flexDirection: 'row', alignItems: 'flex-start', gap: 12, paddingVertical: 8 },
  check: {
    width: 24,
    height: 24,
    marginTop: 1,
    borderRadius: 8,
    borderWidth: 2,
    borderColor: cores.primaria,
    alignItems: 'center',
    justifyContent: 'center',
  },
  checkLeitura: { borderColor: cores.borda, borderRadius: 12 },
  checkFeito: { backgroundColor: cores.sucesso, borderColor: cores.sucesso },
  checkOcupado: { opacity: 0.4 },
  checkMarca: { color: cores.textoPrimaria, fontWeight: '800', fontSize: 14 },
  textos: { flex: 1, gap: 2 },
  titulo: { fontSize: 16, color: cores.texto },
  tituloFeito: { color: cores.textoSuave, textDecorationLine: 'line-through' },
  meta: { flexDirection: 'row', flexWrap: 'wrap', gap: 4 },
  categoria: { fontSize: 13, color: cores.textoSuave },
  prazo: { fontSize: 13, color: cores.textoSuave },
  prazoAtrasado: { color: cores.erro, fontWeight: '600' },
  alta: { fontSize: 13, color: cores.aviso, fontWeight: '600' },
});
