# ADR 0010 — Abas criadas pelo usuário

**Status:** aceita · **Data:** 2026-11-27

## Contexto
Cada pessoa organiza coisas diferentes: lista de compras, futebol, treino, filmes. Em vez de
criar uma tela fixa para cada assunto, o app deixa o usuário montar as próprias abas.

## Decisão
- **Dois tipos só:** `lista` (itens com check, "feitos" vão para baixo e podem ser limpos) e
  `notas` (texto livre). Cobrem quase todos os casos sem virar um construtor de formulários.
- **Visual escolhido de listas fixas:** 12 ícones pixel e as 6 cores neon, validados por
  `Literal` no backend (422 para qualquer outro valor). Nome com até 20 letras, sem repetir
  (comparação sem acento e sem maiúscula).
- **Limites:** até 12 abas e 300 itens por aba, para a barra e o banco não crescerem sem fim.
- **Sexto agente (`abas`):** o roteador recebe os nomes das abas existentes, então "coloca
  leite na lista de compras" vai para o agente certo. O agente só adiciona, marca, tira ou
  lista itens, e só cria aba quando o usuário pede. Quem confere se a aba existe e acha o item
  citado é o código. Apagar uma aba inteira só pelo app, com confirmação em dois toques.
- **Sem aprovação:** como as tarefas, tudo fica no banco do AlterMe e é fácil de desfazer.
- **Abas fixas escondíveis:** Hoje, Facul e XP podem sumir da barra (preferência guardada no
  aparelho). Chat e Eu ficam sempre.

## Consequências
- Duas tabelas novas (`abas`, `itens_aba`), criadas no start; nada muda nos dados antigos.
- A barra de abas passou a rolar na horizontal quando há muitas abas.
