import { Pressable, StyleSheet, Text, View } from 'react-native';

import type { Tarefa } from '../api';
import { formatarPrazo, hojeLocal } from '../datas';
import { IconePixel } from '../pixel/icones';
import { PixelBox } from '../pixel/PixelBox';
import { cores, fontes } from '../tema';

const ROTULO_CATEGORIA: Record<string, string> = {
  faculdade: 'faculdade',
  estudo: 'estudo',
  trabalho: 'trabalho',
  diaria: 'rotina',
  pessoal: 'pessoal',
};

type Props = {
  tarefa: Tarefa;
  hoje?: string;
  aoConcluir?: () => void;
  ocupado?: boolean;
};

/** Uma missão (tarefa) com o quadradinho de concluir. */
export function LinhaTarefa({ tarefa, hoje = hojeLocal(), aoConcluir, ocupado }: Props) {
  const feita = tarefa.status === 'concluida';
  const prazo = tarefa.prazo ? formatarPrazo(tarefa.prazo, hoje) : null;
  const corBorda = prazo?.atrasada ? cores.erro : tarefa.prioridade === 'alta' ? cores.ambar : cores.lima;

  return (
    <PixelBox cor={cores.cartao} style={estilos.linha}>
      <Pressable
        onPress={aoConcluir}
        disabled={!aoConcluir || feita || ocupado}
        style={[estilos.check, { borderColor: corBorda }, feita && estilos.checkFeito, ocupado && estilos.ocupado]}
        accessibilityRole="checkbox"
        accessibilityState={{ checked: feita, disabled: !aoConcluir || feita }}
        accessibilityLabel={`Concluir ${tarefa.titulo}`}
        hitSlop={10}
      >
        {feita ? <IconePixel nome="check" cor={cores.textoEscuro} tamanho={14} /> : null}
      </Pressable>
      <View style={estilos.textos}>
        <Text style={[estilos.titulo, feita && estilos.tituloFeito]}>{tarefa.titulo}</Text>
        <Text style={estilos.meta}>
          {ROTULO_CATEGORIA[tarefa.categoria] ?? tarefa.categoria}
          {prazo ? (
            <Text style={prazo.atrasada ? estilos.atrasada : undefined}> · {prazo.texto}</Text>
          ) : null}
          {tarefa.prioridade === 'alta' && !feita ? <Text style={estilos.alta}> · urgente</Text> : null}
        </Text>
      </View>
      {feita ? <Text style={estilos.xp}>+20 XP</Text> : null}
    </PixelBox>
  );
}

const estilos = StyleSheet.create({
  linha: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 14, paddingVertical: 12 },
  check: {
    width: 26,
    height: 26,
    borderWidth: 3,
    alignItems: 'center',
    justifyContent: 'center',
  },
  checkFeito: { backgroundColor: cores.lima, borderColor: cores.lima },
  ocupado: { opacity: 0.4 },
  textos: { flex: 1, gap: 2 },
  titulo: { fontFamily: fontes.textoMedio, fontSize: 15, color: cores.texto },
  tituloFeito: { color: cores.textoSuave, textDecorationLine: 'line-through' },
  meta: { fontFamily: fontes.texto, fontSize: 12, color: cores.textoSuave },
  atrasada: { color: cores.erro, fontFamily: fontes.textoForte },
  alta: { color: cores.ambar, fontFamily: fontes.textoForte },
  xp: { fontFamily: fontes.digital, fontSize: 22, color: cores.lima },
});
