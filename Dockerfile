# syntax=docker/dockerfile:1
FROM python:3.11-slim

ARG LD_GIT_SHA=container-build

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/src \
    LD_PROJECT_ROOT=/app \
    LD_DATA_DIR=/app/data/runtime \
    LD_SYNTHETIC_DIR=/app/data/synthetic \
    LD_CONFIG_DIR=/app/config \
    LD_API_HOST=0.0.0.0 \
    LD_API_PORT=8000 \
    LD_GIT_SHA=${LD_GIT_SHA} \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_SERVER_ADDRESS=0.0.0.0 \
    STREAMLIT_SERVER_PORT=8501 \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml requirements.txt ./
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

COPY README.md ./
COPY config ./config
COPY demo ./demo
COPY scripts ./scripts
COPY src ./src
COPY tests ./tests

RUN python -m pip install --no-deps -e . \
    && mkdir -p /app/data/runtime /app/data/synthetic /app/artifacts/sample_outputs

EXPOSE 8000 8501

CMD ["python", "-m", "uvicorn", "ld_platform.api.app:app", "--host", "0.0.0.0", "--port", "8000"]

