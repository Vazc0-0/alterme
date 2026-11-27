# ADR 0002 — App Android próprio em vez de bot de mensagens

**Status:** aceita · **Data:** 2026-11-27 · **Substitui:** proposta inicial de usar Telegram

## Contexto
A primeira ideia era usar um bot do Telegram como interface, por ser rápido de montar. A experiência desejada, porém, é a de um app completo: tela de chat, agenda do dia, tarefas, cards de aprovação e notificações próprias.

## Decisão
- Interface: app Android próprio em React Native com Expo (TypeScript), distribuído como APK (sem custo de loja). Durante o desenvolvimento, roda no celular pelo Expo Go.
- Comunicação: API REST versionada (`/v1/...`) em FastAPI.
- Autenticação na v0.1: token Bearer único (projeto de um usuário só), comparado em tempo constante; a API falha fechada se o token não estiver configurado.
- Notificações proativas (resumo da manhã, check-in da noite): Firebase Cloud Messaging (gratuito).

## Consequências
- Mais trabalho de interface, mas o projeto passa a mostrar mobile + backend + IA.
- Sem dependência de plataforma de terceiros para a conversa.
- A autenticação por token único deve evoluir (ex.: login com Google) antes de qualquer uso por mais de uma pessoa.
