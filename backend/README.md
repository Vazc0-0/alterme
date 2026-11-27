# AlterMe — backend

FastAPI service with the multi-agent core. See the [main README](../README.md) for the full picture.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate   |   Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(32))"   # paste into API_TOKEN
uvicorn alterme.api.main:app --reload --host 0.0.0.0
```

Interactive docs: <http://localhost:8000/docs>. Tests: `pytest`. Lint: `ruff check . && ruff format --check .`.
