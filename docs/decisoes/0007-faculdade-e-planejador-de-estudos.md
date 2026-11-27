# ADR 0007 — Faculdade e um planejador de estudos sem IA

**Status:** aceita · **Data:** 2026-11-27

## Contexto
Dois agentes novos: Faculdade (grade, provas, entregas) e Estudos (metas e horários). O risco óbvio é deixar o modelo escolher horários: ele não enxerga a agenda inteira e erra conta de tempo.

## Decisão
**Faculdade**
- Aulas viram registros no banco e um **evento semanal recorrente** (RRULE `FREQ=WEEKLY;UNTIL=…`) proposto para aprovação. O fim do semestre é configurável (`FIM_SEMESTRE`).
- Provas e entregas criam automaticamente uma **tarefa** com prazo (prioridade alta se faltar ≤ 7 dias). Se houver horário, também viram evento proposto.
- Aulas repetidas são detectadas (mesma disciplina, dia e horário) e não duplicam.

**Estudos**
- O agente só entende o pedido: criar meta ("AZ-900, 4h/semana"), registrar sessão ("estudei 1h"), planejar ou ver progresso.
- Os horários vêm de um **planejador determinístico** (`validacao/estudos.py`): pega as janelas de estudo configuráveis (`ESTUDO_JANELAS`), tira o que está ocupado (Google Calendar + aulas da grade, com 15 min de folga), arredonda para :00/:30, limita a 2 blocos por dia e reveza entre as metas até cumprir as horas que faltam na semana.
- O resultado é uma proposta como qualquer outra: nada vai para a agenda sem aprovação.

**Resumo do dia**
- Montado por código a partir dos dados (sem IA): não gasta cota e nunca inventa.

## Consequências
- O planejador é 100% testável e previsível; trocar a estratégia (ex.: priorizar prazo) não mexe em prompt.
- Mensagens com vários assuntos podem gerar mais de uma proposta; a API passou a devolver `propostas` (lista), mantendo `proposta` por compatibilidade.
