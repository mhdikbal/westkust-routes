FROM python:3.11-slim

WORKDIR /app

# deps (django, requests, whitenoise, gunicorn, httpx) semua pure-Python/wheel
# → gcc tak perlu, dihapus.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# collectstatic runs in the Compose startup command after runtime settings and
# SECRET_KEY are provided; do not mask a configuration failure during build.

EXPOSE 8001
