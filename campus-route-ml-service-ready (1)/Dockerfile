# syntax=docker/dockerfile:1

# ---------- Stage 1: build wheels ----------
# same base image as Lab 2, pinned by exact version + digest -> reproducible builds
FROM python:3.12.13-slim-bookworm@sha256:4766d8b510c428e595d74b9cc5bbb2fae8e26316fffb4adc89908d79aacd58a2 AS builder
ENV PIP_DEFAULT_TIMEOUT=100
WORKDIR /build
# copy only requirements first -> this layer is cached until requirements change
COPY requirements.txt .
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r requirements.txt


# ---------- Stage 2: small runtime image ----------
FROM python:3.12.13-slim-bookworm@sha256:4766d8b510c428e595d74b9cc5bbb2fae8e26316fffb4adc89908d79aacd58a2 AS runtime

LABEL org.opencontainers.image.title="campus-route" \
      org.opencontainers.image.description="Routes student messages to the right university department"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MODEL_PATH=/app/models/model.joblib

WORKDIR /app

# OS security fixes (fewer findings in the Trivy scan)
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# install from the wheels built in stage 1 (no internet, no build tools in the final image)
COPY requirements.txt .
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels \
    pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt

# non-root user with a fixed UID (Kubernetes runAsNonRoot can check it)
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid app --no-create-home app

# only what the service needs at runtime (no tests, no training code, no data)
COPY --chown=app:app app/ ./app/
# the model is produced by `make train` (or the CI promotion gate) before docker build
COPY --chown=app:app models/model.joblib ./models/model.joblib

USER 10001:10001

EXPOSE 8000

# slim image has no curl, so we use python for the healthcheck
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

# exec form -> uvicorn is PID 1 and receives SIGTERM for a clean shutdown
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
