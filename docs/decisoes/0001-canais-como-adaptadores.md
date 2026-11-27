# ADR 0001 — Núcleo independente da interface

**Status:** aceita · **Data:** 2026-11-27

## Contexto
A interface do AlterMe é um app Android próprio. Ele pode mudar de tecnologia, e no futuro pode surgir outra interface (web, widget, relógio).

## Decisão
O núcleo (`alterme.nucleo`) recebe `MensagemEntrada` e devolve `RespostaSaida`, sem depender de HTTP nem do app. A API (`alterme.api`) só converte as requisições do app para esse contrato.

## Consequências
- O núcleo e os agentes podem ser testados sem app e sem servidor.
- Uma nova interface vira só um novo cliente da mesma API.
