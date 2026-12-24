# Step 1: turn the Python pages into files a web browser can open.
FROM python:3.13-slim AS builder
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt && cp -r /install/. /usr/local/
COPY rxconfig.py ./
COPY assets ./assets
COPY ptut_library ./ptut_library
# The build only needs a throwaway database, never the real one.
RUN DATABASE_URL=sqlite:////tmp/build.db reflex export --frontend-only --no-zip

# Step 2: a small image containing only what is needed to run.
FROM python:3.13-slim
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --from=builder /app/.web/_static ./site
COPY --from=builder /app/.web/backend ./.web/backend
COPY rxconfig.py ./
COPY ptut_library ./ptut_library
RUN useradd --create-home library && chown -R library /app
USER library
# The pages are already built, so tell Reflex not to build them again at startup.
ENV __REFLEX_SKIP_COMPILE=true FRONTEND_DIR=/app/site PYTHONUNBUFFERED=1 PORT=8000
CMD ["sh", "-c", "exec granian --interface asgi --factory ptut_library.ptut_library:app --workers 1 --host 0.0.0.0 --port $PORT"]
