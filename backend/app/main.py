"""Punto de entrada de la API FastAPI."""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.adaptive.feedback_store import FeedbackStore
from app.adaptive.retrain_history import RetrainHistory
from app.adaptive.service import AdaptiveLoop
from app.api.routes import adaptive, auth, health, metrics, scoring
from app.config import get_settings
from app.services.scoring_service import load_scorer

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s - %(message)s")
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    runtime_settings = get_settings()
    app.state.scorer = load_scorer()
    app.state.adaptive = AdaptiveLoop(
        FeedbackStore(runtime_settings.feedback_path),
        RetrainHistory(runtime_settings.retrain_history_path),
    )
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
    description=(
        "Atalaya: sistema adaptativo de detección de fraude por apropiación de cuenta (ATO) "
        "para plataformas digitales con inicio de sesión. "
        "Tesis 2026 — José Aron Soto Picón."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Response-Time"],
)


@app.middleware("http")
async def timing_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Duración por request: log + X-Response-Time."""
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Response-Time"] = f"{duration_ms:.1f}ms"
    if request.url.path != "/health":  # evita spam del healthcheck
        logger.info(
            "%s %s -> %d in %.1fms",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
    return response


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(scoring.router)
app.include_router(metrics.router)
app.include_router(adaptive.router)


@app.get("/", tags=["root"])
def root() -> dict[str, str]:
    return {"name": settings.app_name, "docs": "/docs"}
