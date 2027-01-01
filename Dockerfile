FROM python:3.11-slim

LABEL org.opencontainers.image.source="https://github.com/HarshithVarma-28/QueueSense"
LABEL org.opencontainers.image.description="QueueSense Edge-to-Cloud Multi-Lane Store Hub & Telemetry Server"
LABEL org.opencontainers.image.licenses="MIT"

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    QUEUESENSE_DB_PATH=/data/queuesense_telemetry.db

COPY requirements.txt ./
RUN pip install --no-cache-dir fastapi uvicorn[standard] pydantic websockets pyserial

COPY pyproject.toml MANIFEST.in README.md ./
COPY backend ./backend
COPY dashboard ./dashboard
COPY hardware ./hardware
COPY firmware ./firmware
COPY simulation ./simulation
COPY docs ./docs

RUN mkdir -p /data && pip install --no-cache-dir --no-deps .

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" || exit 1

CMD ["uvicorn", "queuesense_hub.app:app", "--host", "0.0.0.0", "--port", "8000"]
