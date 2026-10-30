# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Stage 1: build the virtualenv with uv (image bundles uv 0.12.24 on
# python:3.12-slim-trixie)
# ---------------------------------------------------------------------------
FROM ghcr.io/astral-sh/uv:0.12.24-python3.12-trixie-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/app/.venv

WORKDIR /app

# uv installs the app's dependencies into the venv at /app/.venv using the
# pinned lockfile; the project itself is not packaged (tool.uv package=false).
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-dev

# ---------------------------------------------------------------------------
# Stage 2: dev container target (builder + dev-group deps + git)
# Not referenced by the runtime stage, so a plain `docker build` skips it.
# ---------------------------------------------------------------------------
FROM builder AS dev

RUN apt-get update \
    && apt-get install -y --no-install-recommends git make \
    && rm -rf /var/lib/apt/lists/*

# The venv lives in-project at /workspace/backend/.venv. Inside the dev
# container the workspace bind mount shadows it, and the devcontainer
# postCreateCommand (`uv sync --locked`) recreates it on the mount; the copy
# baked here is what standalone runs of this image (pre-commit hooks) use.
ENV UV_PROJECT_ENVIRONMENT=/workspace/backend/.venv \
    PATH="/workspace/backend/.venv/bin:$PATH"

WORKDIR /workspace/backend

COPY pyproject.toml uv.lock ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked

# ---------------------------------------------------------------------------
# Stage 3: minimal runtime image
# Must track the same Debian release and Python minor as the uv builder
# image above (currently trixie / 3.12) so the copied venv keeps working.
# ---------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" \
    HOME=/home/app

# curl is only needed for the container health check.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 1001 app \
    && useradd --system --uid 1001 --gid app --create-home --home-dir /home/app app

WORKDIR /app

COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --chown=app:app main.py settings.py telemetry.py uvicorn_config.py ./

USER app

EXPOSE 8000

CMD ["python", "uvicorn_config.py"]
