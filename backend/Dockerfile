# syntax=docker/dockerfile:1
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Solo deps puras (FastAPI + inferencia XGBoost) -> no se necesita gcc ni libpq-dev.
COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Usuario no-root (buena práctica de seguridad)
RUN useradd --create-home appuser

# hornea scorer.joblib si existe
COPY app ./app
# el loop escribe feedback, historial y el modelo promovido
RUN mkdir -p app/data app/artifacts && chown -R appuser app/data app/artifacts

EXPOSE 8000

USER appuser

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
