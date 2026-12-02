# API FastAPI. Dois alvos:
#   dev  -> reload automático e pytest instalado (docker-compose.yml)
#   prod -> imagem enxuta, usuário sem privilégios (docker-compose.prod.yml)
#
# O código fica em /app/backend para que `REPO_ROOT` (app/core/config.py) seja /app,
# igual à estrutura do repositório.

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app/backend

COPY requirements.txt requirements-dev.txt ./


FROM base AS dev

RUN pip install -r requirements.txt -r requirements-dev.txt
COPY . .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"]


FROM base AS prod

RUN pip install -r requirements.txt \
    && useradd --create-home --uid 1000 pdi \
    && mkdir -p /data/uploads \
    && chown -R pdi:pdi /data
COPY --chown=pdi:pdi . .

USER pdi
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
