# AlterMe

> **Me, organized.** A multi-agent AI assistant that manages my routine — meetings, classes, daily tasks, university deadlines and study sessions — through its own Android app. Runs 100% on free tiers.

![status](https://img.shields.io/badge/version-1.2.0-blue) ![tests](https://img.shields.io/badge/tests-121%20passing-brightgreen) ![python](https://img.shields.io/badge/python-3.12+-blue) ![license](https://img.shields.io/badge/license-MIT-green)

The app has a pixel-art, cyberpunk look and a customizable character — my organized *other self* — that levels up from real study minutes and completed tasks.

I type or record a voice note like *"tomorrow I have meetings at 10 and 3pm, and the data structures assignment is due Friday"*. An orchestrator splits it across specialist agents, each one proposes changes, deterministic code validates them, and I approve with one tap in the app before anything lands in my Google Calendar.

## Architecture

```mermaid
flowchart LR
    APP[Android app] -->|REST + Bearer token| API[FastAPI]
    API --> CORE[Core]
    CORE --> ORCH[Orchestrator<br/>router + fan-out]
    ORCH --> AG[Calendar agent]
    ORCH --> TK[Tasks agent]
    ORCH --> UNI[University agent]
    ORCH --> ST[Study agent]
    AG & UNI --> VAL[Validator<br/>deterministic rules]
    ST --> PLAN[Study planner<br/>free-slot search]
    VAL & PLAN -->|after approval| GC[(Google Calendar)]
    TK & UNI & ST --> DB[(SQLite / Postgres)]
    JOBS[Scheduled jobs] -->|push| FCM[Firebase Cloud Messaging] --> APP
```

Key principles:

- **The LLM understands, code decides.** The model only extracts intent into typed structures. Dates come from a precomputed table, scheduling rules are enforced in Python, and study blocks are placed by a deterministic free-slot planner — never by the model.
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
| Database | SQLModel — SQLite locally, Neon Postgres in the cloud |
| Observability | Structured logs (text/JSON), request IDs, in-memory metrics at `/v1/metricas` |
| Evals | 10 real-world scenarios run against the live model (`python -m evals.rodar`) |
| Hosting | Azure Container Apps, scale-to-zero ([deploy guide](docs/deploy.md)) |
| CI & scheduled jobs | GitHub Actions |

## Roadmap

- [x] **v0.1** Foundation: API with auth, Android app with chat screen, Docker, CI
- [x] **v0.2** Calendar agent (Gemini) + Google Calendar + approval cards in the app
- [x] **v0.3** Orchestrator (router + parallel fan-out) + Tasks agent + persistent memory + Today screen
- [x] **v0.4** Voice messages (record in the app, transcribed by Gemini)
- [x] **v0.5** University agent: weekly class schedule (recurring events), exams and deadlines
- [x] **v0.6** Study agent with a deterministic planner + daily summary
- [x] **v0.7** Evals against the real model + observability (request IDs, timings, `/v1/metrics`)
- [x] **v1.0** Cloud-ready: Postgres (Neon), Docker, GitHub Actions → Azure Container Apps, APK via EAS
- [x] **v1.1** "Neon Pixel" redesign, character creator (your *other self*), XP/levels/streak from real activity
- [x] **v1.2** Custom tabs: create your own lists and notes (groceries, football, workouts…) with icon and color; a sixth agent manages them from the chat; hide built-in tabs
- [ ] **v1.3** Push notifications (needs the installed APK) · Google sign-in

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

### Evals (against the real model)

```bash
cd backend
python -m evals.rodar                                   # models from .env
python -m evals.rodar --modelo gemini-flash-lite-latest --sem-reserva
```

Each scenario (e.g. *"preciso entregar o relatório sexta"* said on a Friday) checks routing, extracted dates, tasks, classes, exams, study goals and that nothing is invented. Reports are saved to `backend/evals/resultados/`.

### Deploy

See **[docs/deploy.md](docs/deploy.md)** — Neon + Azure Container Apps + APK, all on free tiers.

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
│   ├── agentes/      # agenda/, tarefas/, faculdade/, estudos/, abas/ + shared date context
│   ├── memoria/      # SQLModel tables and repositories
│   ├── llm/          # provider-agnostic LLM layer (Gemini today)
│   ├── ferramentas/  # Google Calendar client + one-time OAuth script
│   ├── validacao/    # deterministic rules + study planner
│   ├── gamificacao.py      # XP, levels and streak (fixed rules, no AI)
│   ├── observabilidade.py  # logs, request IDs, metrics
│   └── config.py     # settings from environment
├── evals/            # real-model scenarios + scorer
├── tests/            # 121 unit/integration tests, no network
└── Dockerfile
app/
├── App.tsx           # fonts + scrollable tab bar (built-in tabs + tabs you create)
└── src/
    ├── api.ts        # typed client for the backend
    ├── pixel/        # pixel-art kit: stepped boxes, 8x8 icons, the character, skyline
    ├── componentes/  # approval card, mission cards, mic button
    ├── config.ts     # API URL + token in secure storage
    └── telas/        # screens: chat, today, university, study XP, character, custom tabs + editor
docs/decisoes/        # architecture decision records
```

> Code identifiers and comments are in Portuguese (my native language); docs facing visitors are in English.

## License

MIT
