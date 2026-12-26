# syntax=docker/dockerfile:1
# The voice worker on LiveKit Cloud. Deploy it with scripts/deploy.sh, which adds app.config.json.
# The website and API run on Vercel (vercel.json).
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
ENV PYTHONUNBUFFERED=1 UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy HOSTED=1
WORKDIR /app
COPY pyproject.toml uv.lock README.md .python-version ./
RUN uv sync --locked --no-dev --group worker --no-install-project
COPY app.config.json ./
COPY src ./src
RUN uv sync --locked --no-dev --group worker && adduser --disabled-password --gecos "" --uid 10001 appuser
USER appuser
CMD ["/app/.venv/bin/python", "-m", "missucall.worker", "start"]
