"""Prueba de carga de la API con Locust — dimensión D5 (viabilidad operativa).

Mide `LP95 = percentil 95(latencias)` y `TH = Nsol/t` sobre las tres rutas que el analista
ejercita de verdad:

- ``POST /score``          camino caliente: un puntaje por cada intento de login.
- ``POST /score/explain``  el endpoint caro (SHAP); se llama al abrir el detalle de un caso.
- ``POST /feedback``       etiqueta del analista al resolver un reporte.

El payload incluye ``rtt_ms``, que es la feature de mayor peso del modelo. Omitirlo —como
hacía la versión anterior— medía un camino que en producción no existe: sin RTT el evento
entra como NaN y el árbol recorre otra rama (ver 2026-07-16-rtt-default-shap-finding.md).

Uso:
    # 1) API con el artefacto del modelo presente y el reentrenamiento automático apagado
    #    (el ciclo de adaptación se cronometra aparte, como Tad de D2):
    cd backend ; RETRAIN_AUTO=false uvicorn app.main:app --port 8000

    # 2) desde la raíz del repo:
    locust -f research/load/locustfile.py --headless -u 50 -r 25 --run-time 60s \
        --host http://localhost:8000 --csv research/docs/experiments/load_20260815

Si `AUTH_REQUIRED=true`, exporta un token antes: `LOCUST_TOKEN=$(curl ... /auth/login)`.
"""

from __future__ import annotations

import os
import random

from locust import HttpUser, between, tag, task

_COUNTRIES = ["PE", "CL", "AR", "BR", "US", "ES", "RU", "NG", "CN"]
# Distribución realista: la mayoría responde rápido, con cola larga y algunos sin medición.
_RTT_MISSING_RATE = 0.08


def _rtt() -> float | None:
    if random.random() < _RTT_MISSING_RATE:
        return None
    return round(random.gammavariate(2.0, 50.0), 1)


def _event() -> dict[str, object]:
    return {
        "user_id": f"u_{random.randint(0, 9999)}",
        "ip_country": random.choice(_COUNTRIES),
        "account_home_country": "PE",
        "is_new_device": random.random() < 0.2,
        "failed_attempts_prior": random.randint(0, 5),
        "mfa_used": random.random() < 0.7,
        "login_hour": random.randint(0, 23),
        "rtt_ms": _rtt(),
    }


class AnalystTraffic(HttpUser):
    """Mezcla de tráfico: por cada 10 scorings, ~3 explicaciones y ~1 etiqueta."""

    wait_time = between(0.05, 0.2)

    def on_start(self) -> None:
        token = os.environ.get("LOCUST_TOKEN")
        if token:
            self.client.headers["Authorization"] = f"Bearer {token}"

    @tag("score")
    @task(10)
    def score(self) -> None:
        self.client.post("/score", json=_event(), name="/score")

    @tag("explain")
    @task(3)
    def explain(self) -> None:
        self.client.post("/score/explain", json=_event(), name="/score/explain")

    @tag("feedback")
    @task(1)
    def feedback(self) -> None:
        self.client.post(
            "/feedback",
            json={"event": _event(), "is_fraud": random.random() < 0.1},
            name="/feedback",
        )
