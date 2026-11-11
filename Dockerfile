# =========================================================================
# Multi-stage Dockerfile
# Stage 1 "builder": install dependencies into a virtualenv.
# Stage 2 "final":   copy ONLY the venv + app code -> small, clean image.
# Why two stages? Build tools and caches stay in stage 1 and never ship.
# =========================================================================

# --- Stage 1: builder ---------------------------------------------------
# Pin an exact base image (not :latest) so builds are reproducible.
FROM python:3.12-slim AS builder

# Don't write .pyc files, and don't buffer stdout (logs appear immediately).
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Copy ONLY requirements first. Docker caches each layer; as long as
# requirements.txt is unchanged, the slow "pip install" layer is reused
# even when your app code changes. Huge speed-up on every rebuild.
COPY requirements.txt .

# Build an isolated virtualenv we can copy wholesale into the final stage.
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# --- Stage 2: final -----------------------------------------------------
FROM python:3.12-slim AS final

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Create an unprivileged user. Running as root inside a container is a
# security risk (a container escape would be root on the host).
RUN useradd --create-home --uid 1000 appuser

WORKDIR /app

# Bring the ready-made venv from the builder stage.
COPY --from=builder /opt/venv /opt/venv

# Copy application code (respecting .dockerignore).
COPY --chown=appuser:appuser app ./app

USER appuser

EXPOSE 8000

# Healthcheck: Docker marks the container "healthy/unhealthy" using this.
# compose + CI use it to know the app is actually up, not just started.
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0) if urllib.request.urlopen('http://127.0.0.1:8000/health').status==200 else sys.exit(1)"

# No --reload in production. Workers tuned later per CPU.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
