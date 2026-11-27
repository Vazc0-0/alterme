import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import {
  type AbaUsuario,
  apagarAba,
  type CorNeon,
  criarAba,
  editarAba,
  ErroApi,
  ICONES_ABA,
  type IconeAba,
  type TipoAba,
} from '../api';
import type { ConfigApi } from '../config';
import { IconePixel } from '../pixel/icones';
import { COR_NEON } from '../pixel/Mascote';
import { PixelBox } from '../pixel/PixelBox';
import { Aviso, BotaoPixel, Cabecalho, Rotulo, TextoPixel } from '../pixel/ui';
import { cores, fontes } from '../tema';

const CORES: CorNeon[] = ['ciano', 'magenta', 'lima', 'ambar', 'roxo', 'grafite'];

// Atalhos para começar rápido
const MODELOS: { nome: string; tipo: TipoAba; icone: IconeAba; cor: CorNeon }[] = [
  { nome: 'Compras', tipo: 'lista', icone: 'carrinho', cor: 'lima' },
  { nome: 'Futebol', tipo: 'notas', icone: 'bola', cor: 'ciano' },
  { nome: 'Estudos', tipo: 'lista', icone: 'livro', cor: 'ambar' },
  { nome: 'Treino', tipo: 'lista', icone: 'haltere', cor: 'magenta' },
  { nome: 'Filmes', tipo: 'lista', icone: 'estrela', cor: 'roxo' },
  { nome: 'Ideias', tipo: 'notas', icone: 'nota', cor: 'ciano' },
];

type Props = {
  config: ConfigApi;
  /** Sem aba = criar uma nova */
  aba?: AbaUsuario;
  aoSalvar: (aba: AbaUsuario) => void;
  aoApagar: (id: number) => void;
  aoCancelar: () => void;
};

export function TelaEditorAba({ config, aba, aoSalvar, aoApagar, aoCancelar }: Props) {
  const [nome, setNome] = useState(aba?.nome ?? '');
  const [tipo, setTipo] = useState<TipoAba>(aba?.tipo ?? 'lista');
  const [icone, setIcone] = useState<IconeAba>(aba?.icone ?? 'estrela');
  const [cor, setCor] = useState<CorNeon>(aba?.cor ?? 'ciano');
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);
  const [confirmarApagar, setConfirmarApagar] = useState(false);
  const corHex = COR_NEON[cor];

  async function salvar() {
    setSalvando(true);
    setErro(null);
    try {
      const salva = aba
        ? await editarAba(config, aba.id, { nome: nome.trim(), icone, cor })
        : await criarAba(config, { nome: nome.trim(), tipo, icone, cor });
      aoSalvar(salva);
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não consegui salvar a aba.');
    } finally {
      setSalvando(false);
    }
  }

  async function apagar() {
    if (!aba) return;
    if (!confirmarApagar) {
      setConfirmarApagar(true);
      return;
    }
    setSalvando(true);
    try {
      await apagarAba(config, aba.id);
      aoApagar(aba.id);
    } catch (e) {
      setErro(e instanceof ErroApi ? e.message : 'Não consegui apagar a aba.');
      setSalvando(false);
    }
  }

  return (
    <ScrollView style={estilos.container} contentContainerStyle={estilos.conteudo} keyboardShouldPersistTaps="handled">
      <Cabecalho
        titulo={aba ? 'EDITAR ABA' : 'NOVA ABA'}
        direita={
          <Pressable onPress={aoCancelar} accessibilityRole="button" hitSlop={10}>
            <TextoPixel tamanho={9} cor={cores.textoSuave}>
              VOLTAR
            </TextoPixel>
          </Pressable>
        }
      />
      <View style={estilos.miolo}>
        {/* Prévia de como fica na barra */}
        <PixelBox cor={cores.hero} style={estilos.previa}>
          <PixelBox cor={corHex} style={estilos.previaAba}>
            <IconePixel nome={icone} cor={cores.textoEscuro} fundo={corHex} tamanho={28} />
          </PixelBox>
          <TextoPixel tamanho={12} cor={corHex}>
            {(nome.trim() || 'SUA ABA').toUpperCase()}
          </TextoPixel>
          <Text style={estilos.previaTipo}>
            {tipo === 'lista' ? 'lista com check' : 'notas livres'}
          </Text>
        </PixelBox>

        {!aba && (
          <>
            <Rotulo>ATALHOS</Rotulo>
            <View style={estilos.opcoes}>
              {MODELOS.map((m) => (
                <Pressable
                  key={m.nome}
                  onPress={() => {
                    setNome(m.nome);
                    setTipo(m.tipo);
                    setIcone(m.icone);
                    setCor(m.cor);
                  }}
                  accessibilityRole="button"
                  accessibilityLabel={`Usar modelo ${m.nome}`}
                >
                  <PixelBox cor={cores.cartao} style={estilos.chip}>
                    <IconePixel nome={m.icone} cor={COR_NEON[m.cor]} fundo={cores.cartao} tamanho={14} />
                    <Text style={estilos.chipTexto}>{m.nome}</Text>
                  </PixelBox>
                </Pressable>
              ))}
            </View>
          </>
        )}

        <Rotulo>NOME</Rotulo>
        <PixelBox cor={cores.cartao} style={estilos.caixa}>
          <TextInput
            value={nome}
            onChangeText={(t) => setNome(t.slice(0, 20))}
            placeholder="ex.: Lista de compras"
            placeholderTextColor={cores.textoSuave}
            style={estilos.entrada}
            maxLength={20}
            accessibilityLabel="Nome da aba"
          />
        </PixelBox>

        {!aba && (
          <>
            <Rotulo>TIPO</Rotulo>
            <View style={estilos.opcoes}>
              {(['lista', 'notas'] as const).map((t) => (
                <Pressable
                  key={t}
                  onPress={() => setTipo(t)}
                  accessibilityRole="radio"
                  accessibilityState={{ selected: tipo === t }}
                  accessibilityLabel={t === 'lista' ? 'Tipo lista' : 'Tipo notas'}
                >
                  <PixelBox cor={tipo === t ? cores.lima : cores.cartao} style={estilos.chipGrande}>
                    <TextoPixel tamanho={8} cor={tipo === t ? cores.textoEscuro : cores.textoSuave}>
                      {t === 'lista' ? 'LISTA' : 'NOTAS'}
                    </TextoPixel>
                    <Text style={[estilos.chipAjuda, tipo === t && { color: cores.textoEscuro }]}>
                      {t === 'lista' ? 'itens com check' : 'anotações livres'}
                    </Text>
                  </PixelBox>
                </Pressable>
              ))}
            </View>
          </>
        )}

        <Rotulo>ÍCONE</Rotulo>
        <View style={estilos.opcoes}>
          {ICONES_ABA.map((i) => {
            const ativo = i === icone;
            return (
              <Pressable
                key={i}
                onPress={() => setIcone(i)}
                accessibilityRole="radio"
                accessibilityState={{ selected: ativo }}
                accessibilityLabel={`Ícone ${i}`}
              >
                <PixelBox cor={ativo ? corHex : cores.cartao} style={estilos.quadrado}>
                  <IconePixel
                    nome={i}
                    cor={ativo ? cores.textoEscuro : cores.textoSuave}
                    fundo={ativo ? corHex : cores.cartao}
                    tamanho={22}
                  />
                </PixelBox>
              </Pressable>
            );
          })}
        </View>

        <Rotulo>COR</Rotulo>
        <View style={estilos.opcoes}>
          {CORES.map((c) => (
            <Pressable
              key={c}
              onPress={() => setCor(c)}
              accessibilityRole="radio"
              accessibilityState={{ selected: c === cor }}
              accessibilityLabel={`Cor ${c}`}
            >
              <PixelBox cor={cores.cartao} borda={c === cor ? cores.branco : undefined} style={estilos.quadrado}>
                <View style={[estilos.amostra, { backgroundColor: COR_NEON[c] }]} />
              </PixelBox>
            </Pressable>
          ))}
        </View>

        {erro ? <Aviso texto={erro} erro /> : null}
        <BotaoPixel
          rotulo={aba ? 'SALVAR' : 'CRIAR ABA'}
          aoTocar={salvar}
          cor={corHex}
          desativado={!nome.trim()}
          carregando={salvando}
          style={estilos.botao}
        />
        {aba && (
          <BotaoPixel
            rotulo={confirmarApagar ? 'TOCA DE NOVO PRA APAGAR' : 'APAGAR ABA'}
            aoTocar={apagar}
            cor={confirmarApagar ? cores.erro : cores.cartao}
            borda={cores.erro}
            corTexto={confirmarApagar ? cores.textoEscuro : cores.erro}
            desativado={salvando}
          />
        )}
        {aba && confirmarApagar ? (
          <Text style={estilos.alerta}>Apaga a aba e tudo que tem nela. Não dá pra desfazer.</Text>
        ) : null}
      </View>
    </ScrollView>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  conteudo: { paddingBottom: 32 },
  miolo: { paddingHorizontal: 16, gap: 8 },
  previa: { alignItems: 'center', paddingVertical: 18, gap: 10 },
  previaAba: { width: 64, height: 64, alignItems: 'center', justifyContent: 'center' },
  previaTipo: { fontFamily: fontes.texto, fontSize: 12, color: cores.textoSuave },
  opcoes: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 12, minHeight: 40 },
  chipTexto: { fontFamily: fontes.textoMedio, fontSize: 13, color: cores.texto },
  chipGrande: { paddingHorizontal: 14, paddingVertical: 10, gap: 4, minWidth: 140 },
  chipAjuda: { fontFamily: fontes.texto, fontSize: 12, color: cores.textoSuave },
  caixa: { minHeight: 48, justifyContent: 'center' },
  entrada: { paddingHorizontal: 14, paddingVertical: 12, fontFamily: fontes.textoMedio, fontSize: 15, color: cores.texto },
  quadrado: { width: 48, height: 48, alignItems: 'center', justifyContent: 'center' },
  amostra: { width: 26, height: 26 },
  botao: { marginTop: 10 },
  alerta: { fontFamily: fontes.texto, fontSize: 12, color: cores.erro, textAlign: 'center' },
});
