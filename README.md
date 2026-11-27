# AlterMe

> **Me, organized.** A multi-agent AI assistant that manages my routine — meetings, classes, daily tasks, university deadlines and study sessions — through its own Android app.

![status](https://img.shields.io/badge/status-v0.1%20foundation-blue) ![python](https://img.shields.io/badge/python-3.12+-blue) ![license](https://img.shields.io/badge/license-MIT-green)

I type or record a voice note like *"tomorrow I have meetings at 10 and 3pm, and the data structures assignment is due Friday"*. An orchestrator splits it across specialist agents, each one proposes changes, deterministic code validates them, and I approve with one tap in the app before anything lands in my Google Calendar.

## Architecture

```mermaid
flowchart LR
    APP[Android app] -->|REST + Bearer token| API[FastAPI]
    API --> CORE[Core]
    CORE --> ORCH[Orchestrator<br/>router + fan-out]
    ORCH --> AG[Calendar agent]
    ORCH --> TK[Tasks agent]
    ORCH -.-> UNI[University agent<br/>v0.5]
    ORCH -.-> ST[Study agent<br/>v0.6]
    AG --> VAL[Validator<br/>deterministic rules]
    VAL -->|after approval| GC[(Google Calendar)]
    AG & TK --> DB[(SQLite / Postgres)]
    JOBS[Scheduled jobs] -->|push| FCM[Firebase Cloud Messaging] --> APP
```

Key principles:

- **The LLM proposes, code validates.** Scheduling rules (no overlaps, working hours, sleep) are enforced in Python, never left to the model.
- **UI-independent core.** The core knows nothing about HTTP or the app, so agents can be tested in isolation ([ADR 0001](docs/decisoes/0001-canais-como-adaptadores.md)).
- **Own app, no third-party chat platform** ([ADR 0002](docs/decisoes/0002-app-proprio-em-vez-de-bot.md)).
- **Human in the loop.** Nothing touches the calendar without approval.
- **Zero cost by design.** Every component runs on a free tier ([ADR 0003](docs/decisoes/0003-stack-gratuita.md)).

## Stack

| Layer | Choice |
|---|---|
| Mobile app | React Native + Expo (TypeScript) |
| API | FastAPI, versioned REST (`/v1`) |
| Agents | Orchestrator: LLM router + parallel fan-out (`asyncio`) → Calendar and Tasks agents ([why not LangGraph yet](docs/decisoes/0005-orquestrador-langgraph-e-tarefas.md)) |
| LLM | Gemini Flash (`google-genai`), Groq fallback *(v0.7)* |
| Speech-to-text | Gemini (native audio input) — same free key, no extra service |
| Database | SQLModel — SQLite locally, Neon Postgres in the cloud *(v1.0)* |
| Push notifications | Firebase Cloud Messaging *(v0.6)* |
| Hosting | Azure Container Apps (scale-to-zero) *(v1.0)* |
| CI & scheduled jobs | GitHub Actions |

## Roadmap

- [x] **v0.1** Foundation: API with auth, Android app with chat screen, Docker, CI
- [x] **v0.2** Calendar agent (Gemini) + Google Calendar + approval cards in the app
- [x] **v0.3** Orchestrator (router + parallel fan-out) + Tasks agent + persistent memory + Today screen
- [x] **v0.4** Voice messages (record in the app, transcribed by Gemini)
- [ ] **v0.5** University agent
- [ ] **v0.6** Study agent + push notifications (morning brief, evening check-in)
- [ ] **v0.7** Evals + observability + provider fallback
- [ ] **v1.0** Cloud deploy

## Running locally

The repo is a monorepo: `backend/` (Python) and `app/` (Expo).

### 1. Backend

Requirements: Python 3.12+.

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(32))"   # paste into API_TOKEN
uvicorn alterme.api.main:app --reload --host 0.0.0.0
```

To let the Calendar agent work, also set `GEMINI_API_KEY` in `.env`, put your Google OAuth desktop client file at `backend/credentials.json`, and authorize once:

```bash
python -m alterme.ferramentas.autorizar_google
```

`--host 0.0.0.0` lets your phone reach it over Wi-Fi. Interactive docs at <http://localhost:8000/docs> (click **Authorize** and paste the token). Docker alternative: `docker compose up api`.

### 2. App

Requirements: Node 20+ and the **Expo Go** app on your Android phone, on the same Wi-Fi as your computer.

```bash
cd app
npm install
npx expo start
```

Scan the QR code with Expo Go. On first launch, enter the API URL (your computer's local IP, e.g. `http://192.168.0.10:8000`) and the same `API_TOKEN`. The token is stored encrypted on the device (`expo-secure-store`).

### Tests and checks

```bash
cd backend && pytest && ruff check . && ruff format --check .
cd app && npx tsc --noEmit && npx expo lint
```

## Project layout

```
backend/
├── src/alterme/
│   ├── api/          # FastAPI app: routes, auth, dependency wiring
│   ├── nucleo/       # UI-independent core: message handling and proposals
│   ├── orquestrador/ # router → agents in parallel → merge
│   ├── agentes/      # specialist agents (agenda/, tarefas/) + shared date context
│   ├── memoria/      # SQLModel tables and repositories
│   ├── llm/          # provider-agnostic LLM layer (Gemini today)
│   ├── ferramentas/  # Google Calendar client + one-time OAuth script
│   ├── validacao/    # deterministic scheduling rules
│   └── config.py     # settings from environment
├── tests/
└── Dockerfile
app/
├── App.tsx           # navigation between chat and settings
└── src/
    ├── api.ts        # typed client for the backend
    ├── componentes/  # approval card, task rows
    ├── config.ts     # API URL + token in secure storage
    └── telas/        # screens: chat, today, settings
docs/decisoes/        # architecture decision records
```

> Code identifiers and comments are in Portuguese (my native language); docs facing visitors are in English.

## License

MIT
