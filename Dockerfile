FROM docker.m.daocloud.io/library/python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    UV_LINK_MODE=copy

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash \
    ca-certificates \
    curl \
    socat \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY . .

RUN mkdir -p generated .skills .vectorstore

# Keep container alive for interactive `docker compose exec` usage.
# A local proxy is started so code using localhost:11434 can reach host Ollama.
CMD ["bash", "-lc", "socat TCP-LISTEN:11434,fork,reuseaddr TCP:host.docker.internal:11434 & sleep infinity"]
