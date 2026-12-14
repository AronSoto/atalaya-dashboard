"""Configuración centralizada (pydantic-settings, leída de variables de entorno / .env)."""

from __future__ import annotations

import pathlib
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Atalaya · API de detección de ATO"
    environment: str = "development"

    # --- Seguridad / JWT ---
    secret_key: str = "dev-only-change-me-min-32-bytes-secret-0123456789"
    access_token_expire_minutes: int = 480
    jwt_algorithm: str = "HS256"
    # El cliente envía `Authorization: Bearer` desde lib/api.ts::apiFetch y maneja el 401.
    auth_required: bool = True

    # --- Usuario demo (solo prototipo de tesis) ---
    demo_username: str = "analyst"
    demo_password: str = "atalaya-demo"

    # --- CORS (origen del frontend Next.js) ---
    # 3001 incluido: Next.js cae ahí solo si 3000 ya está ocupado (dev server previo, etc.).
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:3001"]

    # --- Umbrales del scorer (FPR objetivo 20 % y 1 %: 2026-09-26-indice-de-riesgo.md) ---
    threshold_step_up: float = 0.73
    threshold_block: float = 0.83

    # --- Modelo servido (generado por research/ml/export_model.py) ---
    scorer_artifact_path: pathlib.Path = (
        pathlib.Path(__file__).resolve().parent / "artifacts" / "scorer.joblib"
    )

    # --- Loop adaptativo (feedback → drift → reentrenamiento) ---
    feedback_path: pathlib.Path = (
        pathlib.Path(__file__).resolve().parent / "data" / "feedback.jsonl"
    )
    retrain_history_path: pathlib.Path = (
        pathlib.Path(__file__).resolve().parent / "data" / "retrain_history.jsonl"
    )
    retrain_min_samples: int = 50
    retrain_auto: bool = True
    mlflow_tracking_uri: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
