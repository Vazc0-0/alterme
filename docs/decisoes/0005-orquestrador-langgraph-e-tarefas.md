# ADR 0005 — Orquestrador (roteador + fan-out) e tarefas sem aprovação

**Status:** aceita · **Data:** 2026-11-27

## Contexto
Uma mensagem real mistura assuntos: *"reunião segunda às 9h, entregar o trabalho de ED sexta e estudar pra AZ-900. valeu!"*. Um agente só, com um prompt gigante, erra mais e fica difícil de testar.

## Decisão
1. **Roteador + fan-out.** Um passo `rotear` divide a mensagem por agente (agenda, tarefas, conversa) com saída estruturada. Cada parte vai em paralelo ao agente certo; `juntar` monta uma resposta única, na ordem da mensagem. Conversa simples é respondida pelo próprio roteador (uma chamada de LLM a menos, importante no plano gratuito).
   - **Primeira versão em LangGraph** (`StateGraph` + `Send`). Na máquina de desenvolvimento (Windows), o Controle de Aplicativos bloqueou a DLL nativa do `ormsgpack`, dependência do LangGraph. Em vez de desligar uma proteção do sistema, o mesmo desenho foi reescrito com `asyncio.gather` (~60 linhas, mesma interface `ainvoke`, mesmos testes).
   - **Quando voltar ao LangGraph:** se precisarmos de checkpoints persistentes, pausas para aprovação humana dentro do grafo (`interrupt`) ou fluxos com ciclos. Rodando em Linux (Docker/Azure), o bloqueio não existe.
2. **Agentes são funções injetadas no orquestrador.** Ele não conhece Gemini, Google nem banco; nos testes, tudo é falso e roda sem rede.
3. **Tabela de datas pronta.** Os prompts recebem a lista dos próximos dias (`sexta = 2026-12-04`). Em teste real, o modelo errou "sexta" dita numa sexta ao calcular sozinho; com a tabela, acertou.
4. **Tarefas não passam por aprovação.** Diferente da agenda (ADR 0004), tarefas ficam só no banco do AlterMe, não afetam ninguém e são desfeitas com um toque. Exigir aprovação aqui seria atrito sem ganho. Concluir exige um `tarefa_id` existente; ids inventados pelo modelo são ignorados.
5. **Memória com SQLModel.** Tarefas e propostas vão para o banco (SQLite local, Postgres em produção pela mesma `DATABASE_URL`).

## Consequências
- Erro em um agente não derruba os outros: a resposta traz o que deu certo e avisa o que falhou.
- Mais uma chamada de LLM por mensagem (o roteador), compensada por prompts menores e mais precisos.
