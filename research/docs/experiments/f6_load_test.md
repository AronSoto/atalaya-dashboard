# F6 — Prueba de carga de `/score` (latencia P95)

> **DOBLEMENTE SUPERADO — NO CITAR NADA DE ESTE DOCUMENTO.** Se midió el 2026-06-01 sobre código
> y protocolo que ya no existen: **sin enviar `rtt_ms`** (todos los eventos entraban como `NaN`,
> así que el árbol recorría una rama que en producción no ocurre), con 1 worker y sin ejercitar
> `/score/explain` ni `/feedback`. Fue sustituido por `2026-08-15-carga-lp95-th.md`, que a su vez
> quedó superado por [`2026-08-17-carga-lp95-th.md`](2026-08-17-carga-lp95-th.md) — **la medición
> vigente de D5**.
>
> En particular, el «P95 = 19 ms / 346,7 req/s» de aquí es la cifra que `.claude/00-PROYECTO.md`
> prohíbe citar de forma explícita.

- **Fecha:** 2026-06-01
- **Configuración:** API *model-backed* (`ModelScorer` XGBoost) · 1 worker uvicorn · puerto 8010
- **Herramienta:** Locust 2.44 · 50 usuarios concurrentes · ramp 25/s · 45 s

## Resultado

| Métrica | Valor |
|---|---|
| Requests totales | 15,480 (**0 fallos**) |
| Throughput | 346.7 req/s |
| Latencia P50 | 8 ms |
| Latencia P90 | 16 ms |
| **Latencia P95** | **19 ms** |
| Latencia P99 | 45 ms |
| Latencia máx (cold start) | ~2.2 s (solo el top 0.1%, calentamiento durante el ramp-up) |

## Conclusión

**P95 = 19 ms ≪ 100 ms**, y P99 = 45 ms también bajo el umbral → se satisface el **criterio
operativo de la hipótesis** (latencia de inferencia por transacción < 100 ms), con 0 fallos y
~347 req/s en un único worker. Evidencia de viabilidad para un bróker digital en tiempo real.

## Reproducir

```powershell
# 1) API (con el artefacto del modelo presente: python research/ml/export_model.py)
cd backend ; uvicorn app.main:app --port 8000
# 2) En otra terminal, desde la raíz del repo:
locust -f research/load/locustfile.py --headless -u 50 -r 25 --run-time 60s --host http://localhost:8000
```
