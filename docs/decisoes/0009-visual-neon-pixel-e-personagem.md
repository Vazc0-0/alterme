# ADR 0009 — Visual "Neon Pixel", personagem e gamificação

**Status:** aceita · **Data:** 2026-11-27

## Contexto
O app funcionava, mas tinha cara de formulário. A ideia do projeto é ser "eu, versão organizada", então o app ganhou um personagem (o outro eu) e um visual pixel art cyberpunk, aprovado num protótipo antes de ser implementado.

## Decisão
- **Visual:** fundo roxo-noite, quatro neons (ciano = agenda, magenta = faculdade, lima = missões, âmbar = estudos), fontes Press Start 2P, VT323 e Space Grotesk via `@expo-google-fonts`. Os cantos "em degrau" são desenhados com `react-native-svg` (o React Native não tem `clip-path`).
- **Personagem:** 16x16 pixels montado a partir de opções fixas (capuz, visor ou olhos, pele, roupa, acessório, nome). Fica no backend (`GET /v1/perfil`, `PUT /v1/perfil/avatar`), validado por `Literal`s do Pydantic: valor fora da lista volta 422.
- **XP sem IA:** 1 XP por minuto estudado e 20 XP por tarefa concluída; cada nível pede 50 XP a mais que o anterior. Sequência = dias seguidos com sessão de estudo (se ainda não estudou hoje, conta até ontem). Tudo calculado na hora a partir do banco, então não dá para "inflar" o XP.
- **Sem métrica inventada:** o protótipo tinha uma barra de "preparo pra prova", mas o sistema não liga sessões de estudo a uma prova. Os "chefões" mostram a contagem de dias e se a missão de estudo ligada à prova já foi concluída.
- **Blocos sugeridos:** `GET /v1/estudos` roda o mesmo planejador determinístico em modo só leitura (não cria proposta). Para agendar, o botão "Montar minha semana" manda o pedido pelo chat, que gera a proposta com aprovação.

## Consequências
- Uma tabela nova (`perfil`), criada sozinha no start; os dados existentes continuam valendo.
- O app passou a depender de `react-native-svg` e `expo-font`, ambos suportados pelo Expo Go e pelo EAS sem configuração nativa extra.
