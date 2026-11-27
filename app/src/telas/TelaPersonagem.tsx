import { useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import { type AbaUsuario, type Avatar, ErroApi, type Jogador, salvarAvatar } from '../api';
import { IconePixel } from '../pixel/icones';
import type { ConfigApi } from '../config';
import { type Aba, FIXAS_OCULTAVEIS } from '../navegacao';
import { COR_NEON, COR_PELE, Mascote } from '../pixel/Mascote';
import { PixelBox } from '../pixel/PixelBox';
import { Aviso, BarraSegmentos, BotaoPixel, Cabecalho, Rotulo, TextoPixel } from '../pixel/ui';
import { cores, fontes } from '../tema';
import { TelaConfig } from './TelaConfig';

type Props = {
  config: ConfigApi;
  avatar: Avatar;
  jogador: Jogador | null;
  aoSalvarAvatar: (avatar: Avatar) => void;
  aoSalvarConfig: (config: ConfigApi) => void;
  abas: AbaUsuario[];
  ocultas: string[];
  aoAlternarOculta: (id: string) => void;
  irPara: (aba: Aba) => void;
};

type Opcao<T> = { valor: T; rotulo: string; cor?: string };

const NEON: Opcao<Avatar['capuz']>[] = (Object.keys(COR_NEON) as Avatar['capuz'][]).map((c) => ({
  valor: c,
  rotulo: c,
  cor: COR_NEON[c],
}));
const VISOR: Opcao<Avatar['cor_visor']>[] = (['ciano', 'magenta', 'lima', 'ambar'] as const).map((c) => ({
  valor: c,
  rotulo: c,
  cor: COR_NEON[c],
}));
const PELE: Opcao<Avatar['pele']>[] = (Object.keys(COR_PELE) as Avatar['pele'][]).map((p, i) => ({
  valor: p,
  rotulo: `tom ${i + 1}`,
  cor: COR_PELE[p],
}));
const ROSTO: Opcao<Avatar['rosto']>[] = [
  { valor: 'visor', rotulo: 'VISOR' },
  { valor: 'olhos', rotulo: 'OLHOS' },
];
const ACESSORIO: Opcao<Avatar['acessorio']>[] = [
  { valor: 'antena', rotulo: 'ANTENA' },
  { valor: 'fone', rotulo: 'FONE' },
  { valor: 'coroa', rotulo: 'COROA' },
  { valor: 'nenhum', rotulo: 'NADA' },
];

/** Editor do "outro eu": monta o personagem que aparece no app todo. */
export function TelaPersonagem({
  config,
  avatar,
  jogador,
  aoSalvarAvatar,
  aoSalvarConfig,
  abas,
  ocultas,
  aoAlternarOculta,
  irPara,
}: Props) {
  const [rascunho, setRascunho] = useState<Avatar>(avatar);
  const [salvando, setSalvando] = useState(false);
  const [mensagem, setMensagem] = useState<{ texto: string; erro?: boolean } | null>(null);
  const [mostrarConexao, setMostrarConexao] = useState(false);

  const mudou = JSON.stringify(rascunho) !== JSON.stringify(avatar);
  const nomeOk = rascunho.nome.trim().length > 0;
  const definir = <K extends keyof Avatar>(campo: K, valor: Avatar[K]) => {
    setRascunho((a) => ({ ...a, [campo]: valor }));
    setMensagem(null);
  };

  async function salvar() {
    setSalvando(true);
    try {
      const perfil = await salvarAvatar(config, { ...rascunho, nome: rascunho.nome.trim() });
      aoSalvarAvatar(perfil.avatar);
      setRascunho(perfil.avatar);
      setMensagem({ texto: 'Personagem salvo! Ele já aparece no app todo.' });
    } catch (e) {
      setMensagem({ texto: e instanceof ErroApi ? e.message : 'Não consegui salvar.', erro: true });
    } finally {
      setSalvando(false);
    }
  }

  return (
    <ScrollView style={estilos.container} contentContainerStyle={estilos.conteudo} keyboardShouldPersistTaps="handled">
      <Cabecalho titulo="SEU OUTRO EU" />
      <View style={estilos.miolo}>
        <PixelBox cor={cores.hero} style={estilos.palco}>
          <PixelBox cor={cores.sombra} style={estilos.pedestal}>
            <Mascote avatar={rascunho} tamanho={144} />
          </PixelBox>
          <TextoPixel tamanho={14} cor={cores.lima}>
            {(rascunho.nome.trim() || '???').toUpperCase()}
          </TextoPixel>
          {jogador ? (
            <View style={estilos.nivel}>
              <TextoPixel tamanho={9} cor={cores.ambar}>
                LV {jogador.nivel}
              </TextoPixel>
              <View style={estilos.nivelBarra}>
                <BarraSegmentos fracao={jogador.xp_no_nivel / jogador.xp_proximo} cor={cores.ambar} />
              </View>
              <Text style={estilos.nivelTexto}>{jogador.xp_total} XP</Text>
            </View>
          ) : null}
        </PixelBox>

        <Rotulo>NOME</Rotulo>
        <PixelBox cor={cores.cartao} style={estilos.nomeCaixa}>
          <TextInput
            value={rascunho.nome}
            onChangeText={(t) => definir('nome', t.slice(0, 16))}
            style={estilos.nome}
            placeholder="como seu outro eu se chama"
            placeholderTextColor={cores.textoSuave}
            maxLength={16}
            autoCapitalize="characters"
            accessibilityLabel="Nome do personagem"
          />
        </PixelBox>

        <Escolha titulo="CAPUZ" opcoes={NEON} valor={rascunho.capuz} aoEscolher={(v) => definir('capuz', v)} />
        <Escolha titulo="ROSTO" opcoes={ROSTO} valor={rascunho.rosto} aoEscolher={(v) => definir('rosto', v)} />
        <Escolha titulo="PELE" opcoes={PELE} valor={rascunho.pele} aoEscolher={(v) => definir('pele', v)} />
        <Escolha titulo="ROUPA" opcoes={NEON} valor={rascunho.roupa} aoEscolher={(v) => definir('roupa', v)} />
        <Escolha
          titulo="ACESSÓRIO"
          opcoes={ACESSORIO}
          valor={rascunho.acessorio}
          aoEscolher={(v) => definir('acessorio', v)}
        />
        {/* A cor neon vale para o visor e para o fone; some se nenhum dos dois aparece */}
        {rascunho.rosto === 'visor' || rascunho.acessorio === 'fone' ? (
          <Escolha
            titulo={rascunho.rosto === 'visor' ? 'COR DO VISOR' : 'COR DO FONE'}
            opcoes={VISOR}
            valor={rascunho.cor_visor}
            aoEscolher={(v) => definir('cor_visor', v)}
          />
        ) : null}

        {mensagem ? <Aviso texto={mensagem.texto} erro={mensagem.erro} /> : null}
        <BotaoPixel
          rotulo={mudou ? 'SALVAR PERSONAGEM' : 'SALVO'}
          aoTocar={salvar}
          desativado={!mudou || !nomeOk}
          carregando={salvando}
          style={estilos.salvar}
        />

        <Rotulo>SUAS ABAS</Rotulo>
        <Text style={estilos.ajuda}>
          Crie abas do seu jeito (compras, futebol, treino…). O chat também mexe nelas: “coloca
          arroz na lista de compras”.
        </Text>
        {abas.map((a) => (
          <Pressable
            key={a.id}
            onPress={() => irPara(`editar${a.id}`)}
            accessibilityRole="button"
            accessibilityLabel={`Editar aba ${a.nome}`}
          >
            <PixelBox cor={cores.cartao} style={estilos.abaLinha}>
              <PixelBox cor={COR_NEON[a.cor]} style={estilos.abaIcone}>
                <IconePixel nome={a.icone} cor={cores.textoEscuro} fundo={COR_NEON[a.cor]} tamanho={18} />
              </PixelBox>
              <View style={estilos.abaTextos}>
                <Text style={estilos.abaNome}>{a.nome}</Text>
                <Text style={estilos.abaInfo}>
                  {a.tipo === 'lista' ? `lista · ${a.abertos} em aberto` : 'notas'}
                </Text>
              </View>
              <IconePixel nome="lapis" cor={cores.textoSuave} tamanho={14} />
            </PixelBox>
          </Pressable>
        ))}
        <BotaoPixel
          rotulo="+ CRIAR ABA"
          aoTocar={() => irPara('nova')}
          cor={cores.cartao}
          borda={cores.ciano}
          corTexto={cores.ciano}
          desativado={abas.length >= 12}
        />

        <Rotulo>ABAS FIXAS</Rotulo>
        <View style={estilos.opcoes}>
          {FIXAS_OCULTAVEIS.map((f) => {
            const visivel = !ocultas.includes(f.id);
            return (
              <Pressable
                key={f.id}
                onPress={() => aoAlternarOculta(f.id)}
                accessibilityRole="switch"
                accessibilityState={{ checked: visivel }}
                accessibilityLabel={`Mostrar aba ${f.rotulo}`}
              >
                <PixelBox cor={visivel ? cores.lima : cores.cartao} style={estilos.chip}>
                  <TextoPixel tamanho={8} cor={visivel ? cores.textoEscuro : cores.textoSuave}>
                    {f.rotulo}
                  </TextoPixel>
                </PixelBox>
              </Pressable>
            );
          })}
        </View>
        <Text style={estilos.ajuda}>Toque pra esconder ou mostrar. Chat e Eu ficam sempre.</Text>

        <Pressable
          onPress={() => setMostrarConexao((m) => !m)}
          accessibilityRole="button"
          style={estilos.conexaoBotao}
          hitSlop={8}
        >
          <TextoPixel tamanho={8} cor={cores.ciano}>
            {mostrarConexao ? '▾ CONEXÃO COM O SERVIDOR' : '▸ CONEXÃO COM O SERVIDOR'}
          </TextoPixel>
        </Pressable>
        {mostrarConexao ? (
          <TelaConfig
            inicial={config}
            embutida
            aoSalvar={(c) => {
              aoSalvarConfig(c);
              setMostrarConexao(false);
            }}
          />
        ) : null}
      </View>
    </ScrollView>
  );
}

type EscolhaProps<T extends string> = {
  titulo: string;
  opcoes: Opcao<T>[];
  valor: T;
  aoEscolher: (v: T) => void;
};

function Escolha<T extends string>({ titulo, opcoes, valor, aoEscolher }: EscolhaProps<T>) {
  return (
    <View style={estilos.escolha}>
      <Rotulo>{titulo}</Rotulo>
      <View style={estilos.opcoes}>
        {opcoes.map((o) => {
          const ativa = o.valor === valor;
          return (
            <Pressable
              key={o.valor}
              onPress={() => aoEscolher(o.valor)}
              accessibilityRole="radio"
              accessibilityState={{ selected: ativa }}
              accessibilityLabel={`${titulo}: ${o.rotulo}`}
            >
              <PixelBox
                cor={o.cor ? cores.cartao : ativa ? cores.lima : cores.cartao}
                borda={ativa ? cores.lima : undefined}
                style={o.cor ? estilos.amostraCaixa : estilos.chip}
              >
                {o.cor ? (
                  <View style={[estilos.amostra, { backgroundColor: o.cor }]} />
                ) : (
                  <TextoPixel tamanho={8} cor={ativa ? cores.textoEscuro : cores.textoSuave}>
                    {o.rotulo}
                  </TextoPixel>
                )}
              </PixelBox>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const estilos = StyleSheet.create({
  container: { flex: 1, backgroundColor: cores.fundo },
  conteudo: { paddingBottom: 32 },
  miolo: { paddingHorizontal: 16, gap: 8 },
  palco: { alignItems: 'center', paddingVertical: 20, gap: 14 },
  pedestal: { padding: 14 },
  nivel: { alignSelf: 'stretch', flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 20 },
  nivelBarra: { flex: 1 },
  nivelTexto: { fontFamily: fontes.digital, fontSize: 22, color: cores.textoSuave },
  nomeCaixa: { minHeight: 48, justifyContent: 'center' },
  nome: {
    paddingHorizontal: 14,
    paddingVertical: 12,
    fontFamily: fontes.pixel,
    fontSize: 12,
    color: cores.texto,
  },
  escolha: { gap: 2 },
  opcoes: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: { minHeight: 44, paddingHorizontal: 14, justifyContent: 'center' },
  amostraCaixa: { width: 48, height: 48, alignItems: 'center', justifyContent: 'center' },
  amostra: { width: 28, height: 28 },
  salvar: { marginTop: 8 },
  conexaoBotao: { marginTop: 18, paddingVertical: 8 },
  ajuda: { fontFamily: fontes.texto, fontSize: 13, lineHeight: 19, color: cores.textoSuave },
  abaLinha: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 12, paddingVertical: 10 },
  abaIcone: { width: 36, height: 36, alignItems: 'center', justifyContent: 'center' },
  abaTextos: { flex: 1, gap: 2 },
  abaNome: { fontFamily: fontes.textoForte, fontSize: 15, color: cores.texto },
  abaInfo: { fontFamily: fontes.texto, fontSize: 12, color: cores.textoSuave },
});
