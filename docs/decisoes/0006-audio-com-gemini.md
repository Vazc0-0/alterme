# ADR 0006 — Mensagens de voz transcritas pelo Gemini

**Status:** aceita · **Data:** 2026-11-27 · **Substitui em parte:** ADR 0003 (Groq Whisper)

## Contexto
O plano era transcrever áudio com o Whisper do Groq. Isso exigiria uma conta, uma chave e um cliente a mais. O Gemini, que já usamos, aceita áudio como entrada.

## Decisão
- O app grava com `expo-audio` (Android: `.m4a`/AAC; navegador: `.webm`/Opus) e envia para `POST /v1/audio` (multipart).
- O backend normaliza o tipo (`audio/x-m4a` → `audio/mp4`, `video/webm` → `audio/webm`), limita a 10 MB e transcreve com o Gemini, usando o mesmo fallback entre modelos dos agentes.
- O texto transcrito segue **exatamente** o caminho de uma mensagem digitada (roteador → agentes). A resposta devolve `transcricao`, e o app troca o balão "🎙️ Mensagem de voz…" pelo que foi entendido, para o usuário conferir.
- Testado com fala real em português (gerada por TTS) nos dois formatos: transcrição correta, incluindo horários e nomes.

## Consequências
- Nenhum serviço novo; continua tudo grátis.
- Uma chamada de LLM a mais por mensagem de voz (transcrição), contando no limite diário do plano gratuito.
- Se a qualidade não bastar em ambiente ruidoso, o `Transcritor` é um protocolo: dá para plugar Whisper sem mexer no resto.
