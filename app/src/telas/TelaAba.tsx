import { useCallback, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import {
  type AbaComItens,
  adicionarItem,
  apagarItem,
  buscarAba,
  editarItem,
  ErroApi,
  type ItemAba,
  limparFeitos,
} from '../api';
import type { ConfigApi } from '../config';
import { IconePixel } from '../pixel/icones';
import { COR_NEON } from '../pixel/Mascote';
import { PixelBox } from '../pixel/PixelBox';
import { Aviso, BotaoPixel, Rotulo, TextoPixel } from '../pixel/ui';
import { cores, fontes } from '../tema';
import { useDados } from '../useDados';

type Props = {
  config: ConfigApi;
  abaId: number;
  aoEditar: () => void;
  aoMudar: () => void;
};

/** Uma aba criada pelo usuário: lista com check ou notas livres. */
export function TelaAba({ config, abaId, aoEditar, aoMudar }: Props) {
  const buscar = useCallback(() => buscarAba(config, abaId), [config, abaId]);
  const { dados, setDados, erro, setErro, atualizando, recarregar } = useDados<AbaComItens>(
    buscar,
    'Não consegui abrir a aba.',
  );
  const [texto, setTexto] = useState('');
  const [ocupado, setOcupado] = useState(false);

  const falhou = (e: unknown) => setErro(e instanceof ErroApi ? e.message : 'Algo deu errado.');

  async function adicionar() {
    const t = texto.trim();
    if (!t || ocupado) return;
    setOcupado(true);
    try {
      const item = await adicionarItem(config, abaId, t);
      setTexto('');
      setDados((d) => d && { ...d, itens: [...d.itens.filter((i) => !i.feito), item, ...d.itens.filter((i) => i.feito)] });
      aoMudar();
    } catch (e) {
      falhou(e);
    } finally {
      setOcupado(false);
    }
  }

  async function alternar(item: ItemAba) {
    const feito = !item.feito;
    setDados((d) => d && { ...d, itens: d.itens.map((i) => (i.id === item.id ? { ...i, feito } : i)) });
    try {
      await editarItem(config, abaId, item.id, { feito });
      aoMudar();
    } catch (e) {
      falhou(e);
      recarregar();
    }
  }

  async function remover(item: ItemAba) {
    setDados((d) => d && { ...d, itens: d.itens.filter((i) => i.id !== item.id) });
    try {
      await apagarItem(config, abaId, item.id);
      aoMudar();
    } catch (e) {
      falhou(e);
      recarregar();
    }
  }

  async function limpar() {
    try {
      setDados(await limparFeitos(config, abaId));
    } catch (e) {
      falhou(e);
    }
  }

  if (!dados && !erro) {
    return (
      <View style={estilos.centro}>
        <ActivityIndicator color={cores.ciano} />
      </View>
    );
  }

  const aba = dados?.aba;
  const cor = aba ? COR_NEON[aba.cor] : cores.ciano;
  const lista = aba?.tipo !== 'notas';
  const abertos = dados?.itens.filter((i) => !i.feito) ?? [];
  const feitos = dados?.itens.filter((i) => i.feito) ?? [];

  return (
    <View style={estilos.container}>
      <View style={estilos.cab}>
        {aba ? (
          <PixelBox cor={cor} style={estilos.cabIcone}>
            <IconePixel nome={aba.icone} cor={cores.textoEscuro} fundo={cor} tamanho={22} />
          </PixelBox>
        ) : null}
        <View style={estilos.cabTextos}>
          <TextoPixel tamanho={9} cor={cores.magenta}>
            ALTER//ME
          </TextoPixel>
          <TextoPixel tamanho={13} cor={cor}>
            {(aba?.nome ?? '').toUpperCase()}
          </TextoPixel>
        </View>
        <Pressable onPress={aoEditar} accessibilityRole="button" accessibilityLabel="Editar aba" hitSlop={10}>
          <PixelBox cor={cores.cartao} style={estilos.editar}>
            <IconePixel nome="lapis" cor={cores.textoSuave} tamanho={16} />
          </PixelBox>
        </Pressable>
      </View>

      <ScrollView
        style={estilos.rolagem}
        contentContainerStyle={estilos.conteudo}
        keyboardShouldPersistTaps="handled"
        refreshControl={<RefreshControl refreshing={atualizando} onRefresh={recarregar} tintColor={cor} />}
      >
        {erro ? <Aviso texto={erro} erro /> : null}
        {dados && dados.itens.length === 0 ? (
          <Aviso
            texto={
              lista
                ? 'Vazia por enquanto. Escreve aqui embaixo ou fala no chat, tipo “coloca leite na ' +
                  `${aba?.nome ?? 'aba'}”.`
                : 'Nenhuma nota ainda. Escreve aqui embaixo ou dita no chat.'
            }
          />
        ) : null}

        {lista ? (
          <>
            {abertos.map((i) => (
              <LinhaItem key={i.id} item={i} cor={cor} aoMarcar={() => alternar(i)} aoApagar={() => remover(i)} />
            ))}
            {feitos.length > 0 && (
              <>
                <View style={estilos.feitosCab}>
                  <Rotulo>FEITOS · {feitos.length}</Rotulo>
                  <Pressable onPress={limpar} accessibilityRole="button" hitSlop={8}>
                    <TextoPixel tamanho={8} cor={cores.erro}>
                      LIMPAR
                    </TextoPixel>
                  </Pressable>
                </View>
                {feitos.map((i) => (
                  <LinhaItem key={i.id} item={i} cor={cor} aoMarcar={() => alternar(i)} aoApagar={() => remover(i)} />
                ))}
              </>
            )}
          </>
        ) : (
          dados?.itens.map((i) => (
            <PixelBox key={i.id} cor={cores.cartao} borda={cores.hero} style={estilos.nota}>
              <Text style={estilos.notaTexto}>{i.texto}</Text>
              <Pressable onPress={() => remover(i)} accessibilityRole="button" accessibilityLabel={`Apagar nota ${i.texto}`} hitSlop={8}>
                <IconePixel nome="lixo" cor={cores.textoSuave} fundo={cores.cartao} tamanho={14} />
              </Pressable>
            </PixelBox>
          ))
        )}
      </ScrollView>

      <View style={estilos.barra}>
        <PixelBox cor={cores.cartao} style={estilos.entradaCaixa}>
          <TextInput
            value={texto}
            onChangeText={setTexto}
            placeholder={lista ? 'adicionar item…' : 'escrever nota…'}
            placeholderTextColor={cores.textoSuave}
            style={estilos.entrada}
            multiline={!lista}
            maxLength={500}
            onSubmitEditing={lista ? adicionar : undefined}
            submitBehavior={lista ? 'submit' : undefined}
            accessibilityLabel={lista ? 'Novo item' : 'Nova nota'}
          />
        </PixelBox>
        <BotaoPixel
          rotulo="+"
          aoTocar={adicionar}
          cor={cor}
          desativado={!texto.trim()}
          carregando={ocupado}
          style={estilos.botaoMais}
          rotuloAcessivel={lista ? 'Adicionar item' : 'Salvar nota'}
        />
      </View>
    </View>
  );
}

type LinhaProps = { item: ItemAba; cor: string; aoMarcar: () => void; aoApagar: () => void };

function LinhaItem({ item, cor, aoMarcar, aoApagar }: LinhaProps) {
  return (
    <PixelBox cor={cores.cartao} style={estilos.linha}>
      <Pressable
        onPress={aoMarcar}
        style={[estilos.check, { borderColor: cor }, item.feito && { backgroundColor: cor }]}
        accessibilityRole="checkbox"
        accessibilityState={{ checked: item.feito }}
        accessibilityLabel={item.texto}
        hitSlop={10}
      >
        {item.feito ? <IconePixel nome="check" cor={cores.textoEscuro} tamanho={14} /> : null}
      </Pressable>
      <Text style={[estilos.itemTexto, item.feito && estilos.itemFeito]}>{item.texto}</Text>
      <Pressable onPress={aoApagar} accessibilityRole="button" accessibilityLabel={`Apagar ${item.texto}`} hitSlop={8}>
        <IconePixel nome="lixo" cor={cores.textoSuave} fundo={cores.cartao} tamanho={14} />
      </Pressable>
    </PixelBox>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  centro: { flex: 1, alignItems: 'center', justifyContent: 'center', backgroundColor: cores.fundo },
  cab: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 16, paddingTop: 16, paddingBottom: 12 },
  cabIcone: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  cabTextos: { flex: 1, gap: 4 },
  editar: { width: 40, height: 40, alignItems: 'center', justifyContent: 'center' },
  rolagem: { flex: 1 },
  conteudo: { paddingHorizontal: 16, paddingBottom: 16, gap: 8 },
  linha: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 14, paddingVertical: 12 },
  check: { width: 26, height: 26, borderWidth: 3, alignItems: 'center', justifyContent: 'center' },
  itemTexto: { flex: 1, fontFamily: fontes.textoMedio, fontSize: 15, color: cores.texto },
  itemFeito: { color: cores.textoSuave, textDecorationLine: 'line-through' },
  feitosCab: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginTop: 6 },
  nota: { flexDirection: 'row', gap: 10, padding: 14, alignItems: 'flex-start' },
  notaTexto: { flex: 1, fontFamily: fontes.texto, fontSize: 15, lineHeight: 22, color: cores.texto },
  barra: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    gap: 8,
    padding: 12,
    borderTopWidth: 2,
    borderTopColor: cores.hero,
    backgroundColor: cores.barra,
  },
  entradaCaixa: { flex: 1, minHeight: 48, justifyContent: 'center' },
  entrada: { maxHeight: 120, minHeight: 48, paddingHorizontal: 14, paddingVertical: 12, fontFamily: fontes.texto, fontSize: 15, color: cores.texto },
  botaoMais: { width: 56 },
});
