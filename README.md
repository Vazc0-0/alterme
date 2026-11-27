# AlterMe

> **Me, organized.** A multi-agent AI assistant that runs my routine (meetings, classes, tasks, university deadlines, study sessions and my own custom lists) through its own Android app. 100% free tiers.

![version](https://img.shields.io/badge/version-1.2.0-blue) ![tests](https://img.shields.io/badge/tests-121%20passing-brightgreen) ![python](https://img.shields.io/badge/python-3.12+-blue) ![expo](https://img.shields.io/badge/Expo-SDK%2058-000020) ![license](https://img.shields.io/badge/license-MIT-green)

<p align="center">
  <img src="docs/screenshots/today.png" width="200" alt="Today screen with the pixel-art character and a summary of the day">
  <img src="docs/screenshots/chat.png" width="200" alt="Chat with a new mission and an event waiting for approval">
  <img src="docs/screenshots/study-xp.png" width="200" alt="Study screen with level, XP bar, streak and suggested study blocks">
  <img src="docs/screenshots/custom-tab-list.png" width="200" alt="A custom grocery list tab">
</p>

I type or record a voice note like *"tomorrow I have meetings at 10 and 3pm, the data structures assignment is due Friday, and put coffee on the grocery list"*. An orchestrator splits the message across six specialist agents that run in parallel. Each agent turns its part into typed data. Plain Python validates it. Anything that touches my Google Calendar waits for one tap of approval in the app.

The app has a pixel-art, cyberpunk look and a character I design myself, my organized *other self*. It levels up from real study minutes and completed tasks.

---

## What it does

| | |
|---|---|
| 🗓️ **Calendar** | "Meeting with the client Monday 10am" becomes an event card. Nothing is created until I approve it. Conflicts with existing events are flagged first. |
| ✅ **Tasks ("missions")** | "Pay the bill by Friday" creates a task with category, deadline and priority. "Done with the bill" completes it. |
| 🎓 **University** | "GA Mondays 7pm to 8:40pm" becomes a weekly recurring event until the end of the semester. Exams and assignments show up as **bosses** with a day countdown and their linked study mission. |
| 📚 **Study** | Weekly goals ("AZ-900, 4h a week"), logged sessions, and a planner that fits study blocks into my real free time (calendar and classes, with buffers). |
| 🗂️ **Custom tabs** | I create my own tabs (groceries, football, workouts, movies…) as checklists or free-form notes, each with its own icon and color. The chat edits them too. |
| 🎙️ **Voice** | Tap the mic, talk, tap again. Gemini transcribes the audio and the same pipeline runs. |
| 🧑‍🎤 **Character & XP** | Hood, visor or eyes, skin tone, outfit, accessory and name. 1 XP per minute studied, 20 XP per completed task, plus a daily study streak. Computed from the database, so it can't be inflated. |
| ☀️ **Today** | A one-sentence summary of the day built by code (no AI, so it costs nothing and never makes things up), plus upcoming items and open missions. |

<p align="center">
  <img src="docs/screenshots/university.png" width="200" alt="University screen with the weekly grid and upcoming exams">
  <img src="docs/screenshots/character.png" width="200" alt="Character editor">
  <img src="docs/screenshots/custom-tab-editor.png" width="200" alt="Creating a custom tab with name, type, icon and color">
</p>

---

## Architecture

```mermaid
flowchart LR
    APP["Android app<br/>(Expo)"] -->|"REST + Bearer token"| API[FastAPI]
    API --> CORE[Core]
    CORE --> ROUTER["Router<br/>(Gemini)"]
    ROUTER -->|"parallel fan-out"| AG[Calendar]
    ROUTER --> TK[Tasks]
    ROUTER --> UNI[University]
    ROUTER --> ST[Study]
    ROUTER --> TABS[Custom tabs]
    ROUTER --> CHAT[Small talk]
    AG & UNI --> VAL["Validator<br/>(plain Python)"]
    ST --> PLAN["Free-slot planner<br/>(plain Python)"]
    VAL & PLAN -->|"after approval"| GC[(Google Calendar)]
    TK & UNI & ST & TABS --> DB[("SQLite / Postgres")]
```

### Design principles

1. **The LLM understands, code decides.** The model only fills typed Pydantic schemas (structured output). Relative dates come from a precomputed table in the prompt, so it never does date math itself. Scheduling rules, conflicts, recurrence and study-block placement are plain Python, covered by tests. ([ADR 0004](docs/decisoes/0004-llm-propoe-codigo-valida.md))
2. **Human in the loop where it matters.** Anything that touches Google Calendar is a proposal that needs approval. Data that lives only in the app (tasks, tabs) is applied directly, because it's easy to undo. ([ADR 0005](docs/decisoes/0005-orquestrador-langgraph-e-tarefas.md))
3. **UI-independent core.** The core knows nothing about HTTP or the app, so every agent can be tested with a fake model. ([ADR 0001](docs/decisoes/0001-canais-como-adaptadores.md))
4. **Own app, no chat platform.** I started with a Telegram bot in mind and dropped it for a real app. ([ADR 0002](docs/decisoes/0002-app-proprio-em-vez-de-bot.md))
5. **Zero cost by design.** Every piece runs on a free tier. ([ADR 0003](docs/decisoes/0003-stack-gratuita.md))

### How a message flows

1. The app sends text (`POST /v1/mensagens`) or audio (`POST /v1/audio`, transcribed by Gemini).
2. The **router** splits the message by agent and gets the names of my custom tabs, so "the grocery list" reaches the right agent.
3. The agents run **in parallel** (`asyncio.gather`). A failing agent doesn't break the others.
4. Each result goes through **deterministic checks**: past dates, conflicts, unknown tasks or tabs, size limits.
5. The answers are **merged in message order**: one reply, plus mission cards and approval cards.
6. **Approve**, and the events go to Google Calendar (including weekly `RRULE` recurrence for classes).

---

## Stack

| Layer | Choice | Why |
|---|---|---|
| Mobile app | React Native + Expo SDK 58 (TypeScript) | One codebase, runs in Expo Go during development, free APK via EAS |
| UI | `react-native-svg` pixel kit, Press Start 2P / VT323 / Space Grotesk | Stepped "pixel" corners and 8x8 icons drawn in SVG (React Native has no `clip-path`) |
| API | FastAPI, versioned REST (`/v1`), Bearer token compared in constant time | Typed, auto-documented, fails closed if no token is configured |
| Agents | Custom orchestrator: LLM router + parallel fan-out | LangGraph's native dependency was blocked by Windows App Control ([ADR 0005](docs/decisoes/0005-orquestrador-langgraph-e-tarefas.md)) |
| LLM | Gemini Flash via `google-genai`, structured output | Free tier. Automatic fallback across models on 404/429/5xx |
| Speech-to-text | Gemini native audio input | Same free key, no extra service ([ADR 0006](docs/decisoes/0006-audio-com-gemini.md)) |
| Database | SQLModel: SQLite locally, Neon Postgres in the cloud | Same code, only `DATABASE_URL` changes |
| Calendar | Google Calendar API (OAuth, Calendar scope only) | Native reminders, so the server doesn't need to run 24/7 |
| Observability | Structured logs (text/JSON), request IDs, metrics at `/v1/metricas` | Per-agent and per-model timings and error counts |
| Hosting | Azure Container Apps with scale-to-zero, image on GHCR | Free / Azure for Students ([ADR 0008](docs/decisoes/0008-deploy-gratuito.md)) |
| CI | GitHub Actions: pytest, ruff, tsc, expo lint | Runs on every push |

---

## Quality

- **121 automated tests** (pytest, no network). The model, calendar and transcriber are faked, and the database is in-memory SQLite. They cover routing, every agent's rules, the study planner, recurrence, conflicts, gamification, custom tabs, auth, CORS and the full API.
- **Evals against the real model.** `python -m evals.rodar` runs 10 real-life scenarios against live Gemini with a fixed clock. One example is *"I need to deliver the report on Friday"* said **on a Friday**, which must mean next week, not today. Each run checks routing, extracted dates, tasks, classes, exams, study goals, and that nothing was invented.
- **Lint & types:** `ruff` (lint + format) on the backend, `tsc --noEmit` and `expo lint` on the app.
- **Visual check:** each version is exported for web and screenshotted headless against a seeded backend.

---

## Running locally

Monorepo: `backend/` (Python) and `app/` (Expo).

### 1. Backend

Requirements: Python 3.12+.

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(32))"   # paste into API_TOKEN
uvicorn alterme.api.main:app --reload --host 0.0.0.0 --port 8000
```

To turn the agents on, set `GEMINI_API_KEY` in `.env` (free at aistudio.google.com). For the calendar, put your Google OAuth desktop client at `backend/credentials.json` and authorize once:

```bash
python -m alterme.ferramentas.autorizar_google
```

Interactive docs: <http://localhost:8000/docs> (click **Authorize**, paste the token). Docker alternative: `docker compose up api`.

### 2. App

Requirements: Node 20+. Use the **Expo Go** app on an Android phone on the same Wi-Fi, or just a browser.

```bash
cd app
npm install
npx expo start      # scan the QR code with Expo Go, or press "w" for the web version
```

On first launch, enter the API URL (on the phone: your computer's local IP, e.g. `http://192.168.0.10:8000`) and the same `API_TOKEN`. On the phone, the token is stored encrypted (`expo-secure-store`).

### Checks

```bash
cd backend && pytest && ruff check . && ruff format --check .
cd app && npx tsc --noEmit && npx expo lint
```

### Evals (real model)

```bash
cd backend
python -m evals.rodar                                    # models from .env
python -m evals.rodar --modelo gemini-flash-lite-latest --sem-reserva
```

Reports are saved to `backend/evals/resultados/`.

### Deploy

See **[docs/deploy.md](docs/deploy.md)** for Neon, Azure Container Apps and the APK via EAS, all on free tiers.

---

## API

All routes except `/health` need `Authorization: Bearer <API_TOKEN>`.

| Method | Route | What it does |
|---|---|---|
| `GET` | `/health` | Health check (public) |
| `POST` | `/v1/mensagens` | Send a text message. Returns the reply, task changes and proposals |
| `POST` | `/v1/audio` | Send a voice message (multipart, up to 10 MB) |
| `POST` | `/v1/propostas/{id}/aprovar` · `/recusar` | Approve (creates the events in Google Calendar) or discard a proposal |
| `GET` | `/v1/hoje` | Today: events, classes, open tasks, upcoming exams, study progress, summary, player |
| `GET` · `POST` | `/v1/tarefas` · `/v1/tarefas/{id}/concluir` | Open tasks, complete one |
| `GET` | `/v1/faculdade` | Class schedule + exams/assignments (with linked mission status) |
| `GET` | `/v1/estudos` | Study progress, level/XP/streak, suggested blocks (read-only) |
| `GET` · `PUT` | `/v1/perfil` · `/v1/perfil/avatar` | Character + player stats, save the character |
| `GET` · `POST` | `/v1/abas` | List / create custom tabs |
| `GET` · `PATCH` · `DELETE` | `/v1/abas/{id}` | Read (with items) / edit / delete a tab |
| `POST` · `PATCH` · `DELETE` | `/v1/abas/{id}/itens[/{item}]` | Add / check, rename / remove items |
| `POST` | `/v1/abas/{id}/limpar` | Remove checked items |
| `GET` | `/v1/metricas` | Calls, errors and timings per route, agent and model |

---

## Roadmap

- [x] **v0.1** Foundation: API with auth, Android app with chat, Docker, CI
- [x] **v0.2** Calendar agent (Gemini) + Google Calendar + approval cards
- [x] **v0.3** Orchestrator (router + parallel fan-out) + Tasks agent + persistent memory + Today screen
- [x] **v0.4** Voice messages transcribed by Gemini
- [x] **v0.5** University agent: weekly recurring classes, exams and deadlines
- [x] **v0.6** Study agent with a deterministic planner + daily summary
- [x] **v0.7** Evals against the real model + observability (request IDs, timings, `/v1/metricas`)
- [x] **v1.0** Cloud-ready: Postgres (Neon), GitHub Actions → Azure Container Apps, APK via EAS
- [x] **v1.1** "Neon Pixel" redesign, character creator, XP / levels / streak
- [x] **v1.2** Custom tabs (checklists and notes) + a sixth agent that edits them from the chat; hideable built-in tabs
- [ ] **v1.3** Push notifications (morning summary, evening check-in) · Google sign-in

---

## Project layout

```
backend/
├── src/alterme/
│   ├── api/            # FastAPI app: routes, auth, dependency wiring
│   ├── nucleo/         # UI-independent core: messages, proposals, tabs, player
│   ├── orquestrador/   # router → agents in parallel → merge
│   ├── agentes/        # agenda/, tarefas/, faculdade/, estudos/, abas/ + shared date table
│   ├── memoria/        # SQLModel tables and repositories
│   ├── llm/            # provider-agnostic LLM layer (Gemini + model fallback)
│   ├── ferramentas/    # Google Calendar client + one-time OAuth script
│   ├── validacao/      # deterministic rules + study planner
│   ├── gamificacao.py  # XP, levels and streak (fixed rules, no AI)
│   ├── observabilidade.py
│   └── config.py
├── evals/              # real-model scenarios + scorer
├── tests/              # 121 tests, no network
└── Dockerfile
app/
├── App.tsx             # fonts + scrollable tab bar (built-in + custom tabs)
└── src/
    ├── api.ts          # typed API client
    ├── pixel/          # pixel-art kit: stepped boxes, icons, character, skyline
    ├── componentes/    # approval card, mission cards, mic button
    └── telas/          # chat, today, university, study XP, character, custom tabs
docs/
├── decisoes/           # 10 architecture decision records (ADRs)
├── screenshots/
└── deploy.md
```

## Architecture decisions

| ADR | Decision |
|---|---|
| [0001](docs/decisoes/0001-canais-como-adaptadores.md) | UI-independent core |
| [0002](docs/decisoes/0002-app-proprio-em-vez-de-bot.md) | Own Android app instead of a chat bot |
| [0003](docs/decisoes/0003-stack-gratuita.md) | 100% free stack |
| [0004](docs/decisoes/0004-llm-propoe-codigo-valida.md) | The LLM proposes, code validates, the user approves |
| [0005](docs/decisoes/0005-orquestrador-langgraph-e-tarefas.md) | Orchestrator design (LangGraph → plain asyncio) and tasks without approval |
| [0006](docs/decisoes/0006-audio-com-gemini.md) | Speech-to-text with Gemini |
| [0007](docs/decisoes/0007-faculdade-e-planejador-de-estudos.md) | University schedule and a study planner without AI |
| [0008](docs/decisoes/0008-deploy-gratuito.md) | Free deploy: Neon + Azure Container Apps + EAS |
| [0009](docs/decisoes/0009-visual-neon-pixel-e-personagem.md) | Neon Pixel look, character and gamification |
| [0010](docs/decisoes/0010-abas-personalizadas.md) | User-created tabs |

> Code identifiers, comments and ADRs are in Portuguese (my native language). Docs for visitors are in English.

## License

MIT. Built by [Gabriel Vaz Franco](https://github.com/Vazc0-0) as a personal portfolio project.
