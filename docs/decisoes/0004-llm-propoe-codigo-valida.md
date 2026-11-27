# ADR 0004 — O LLM propõe, o código valida, o usuário aprova

**Status:** aceita · **Data:** 2026-11-27

## Contexto
Modelos de linguagem erram datas, inventam horários e não garantem regras (ex.: não marcar no passado). Um erro na agenda real custa caro: compromisso perdido ou duplicado.

## Decisão
1. O agente só **extrai** eventos em formato estruturado (Pydantic → JSON Schema → `response_schema` do Gemini). Horário local, sem fuso; o backend aplica o fuso.
2. Um **validador determinístico** em Python bloqueia o que é inválido (passado, duração absurda, horário ilegível) e transforma o que é duvidoso em **avisos** (conflito com a agenda, madrugada).
3. Nada vai para o Google Calendar sem **aprovação explícita** no app. Propostas têm estado (`pendente` → `aprovada`/`recusada`) e não podem ser aprovadas duas vezes.
4. O agente depende do protocolo `ModeloEstruturado`, não do Gemini: trocar de provedor não muda o agente.

## Consequências
- Regras de agenda são testadas sem LLM (testes unitários rápidos, sem rede).
- Um passo a mais para o usuário (aprovar), em troca de confiança.
- Propostas ficam em memória na v0.2; vão para o Postgres na v0.3.
