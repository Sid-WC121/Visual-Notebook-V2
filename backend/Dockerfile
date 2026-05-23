# Backend image — Python 3.11 slim + uv + FastAPI/Polars.
# Build context is the repo root (not ./backend) so the workspace
# pyproject.toml + uv.lock are reachable for `uv sync`.

FROM python:3.11-slim

# uv binary from the official Astral image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

RUN apt-get update \
    && apt-get install -y --no-install-recommends git build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

# Copy the workspace manifest + lockfile, then the backend member.
COPY pyproject.toml uv.lock ./
COPY backend ./backend

# Install the locked dependencies, no dev extras in the image.
RUN uv sync --frozen --no-dev

WORKDIR /workspace/backend

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "--project", "/workspace/backend", \
     "uvicorn", "visual_notebook.main:app", \
     "--host", "0.0.0.0", "--port", "8000"]
