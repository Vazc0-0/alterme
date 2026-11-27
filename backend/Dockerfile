FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    AMBIENTE=prod \
    LOG_FORMATO=json

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
# Inclui o driver do Postgres (Neon)
RUN pip install ".[postgres]"

# Usuário sem privilégios
RUN useradd --create-home alterme
USER alterme

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "alterme.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
