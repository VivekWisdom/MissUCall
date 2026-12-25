# syntax=docker/dockerfile:1
# The voice worker on LiveKit Cloud. The website and API run on Vercel (vercel.json).
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy HOSTED=1
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock backend/README.md backend/.python-version ./
RUN uv sync --locked --no-dev --no-install-project
COPY app.config.json /app/app.config.json
COPY backend/src ./src
RUN uv sync --locked --no-dev && adduser --disabled-password --gecos "" --uid 10001 appuser
USER appuser
CMD ["/app/backend/.venv/bin/python", "-m", "missucall.worker", "start"]
