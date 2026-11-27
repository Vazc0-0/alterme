# ADR 0003 — Stack 100% gratuita

**Status:** aceita · **Data:** 2026-11-27

## Contexto
É um projeto pessoal de portfólio; o custo precisa ser zero.

## Decisão
- LLM: Gemini Flash (Google AI Studio, plano gratuito) como principal; Groq como reserva e para comparação.
- Transcrição: o próprio Gemini (entende áudio direto). Ver ADR 0006.
- Banco: Neon Postgres (Free), SQLite localmente.
- Hospedagem: Azure Container Apps com scale-to-zero (Azure for Students).
- Jobs agendados e CI: GitHub Actions.
- Notificações push no app: Firebase Cloud Messaging.
- Lembretes: notificações nativas do Google Calendar, para não depender de servidor 24/7.

Descartados: Azure OpenAI (bloqueado com frequência em contas Azure for Students) e Claude (pago).

## Consequências
- Limites de taxa dos planos gratuitos → a camada de LLM precisa de fallback automático entre provedores.
- No plano gratuito do Gemini, os prompts podem ser usados pelo Google. Se isso virar problema, invertemos: Groq principal.
