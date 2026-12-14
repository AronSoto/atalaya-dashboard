# 2026-07-17 — Loop MLOps en runtime: feedback → ADWIN → champion-challenger → promoción

**Qué se construyó (cierra el gap del OE3).** El prototipo desplegable ahora ejecuta el ciclo
adaptativo completo en runtime, sin reiniciar la API:

1. `POST /feedback` — el analista etiqueta un login (`is_fraud`); se persiste (JSONL) y el
   error |riesgo − etiqueta| alimenta un **ADWIN** (River) en memoria.
2. Al detectar drift con ≥ `retrain_min_samples` (50 default), se entrena un **challenger**
   XGBoost con el feedback acumulado (split temporal 70/30).
3. **Gate estricto** (plan v4): se promueve solo si `AUC(challenger) > AUC(champion)` en el
   holdout. Al promover: nuevo `scorer.joblib`, recarga en `app.state` (sin redeploy), reset
   del monitor, registro opcional en MLflow (`MLFLOW_TRACKING_URI`).
4. `GET /adaptive/status` y `/health` exponen la versión del campeón vigente.

**Corrida de referencia** (campeón = heurística, ciega al RTT; táctica nueva = fraude con
RTT ~2800 ms):

| Hito | Valor |
|---|---|
| Operación estable | 40 feedbacks legítimos (error ≈ 0) |
| Campaña de ataque (ráfaga de fraudes no vistos) | error = 1.0 sostenido |
| **ADWIN detecta** | n = 64 (24 fraudes tras la ráfaga) |
| **Promoción** (siguiente feedback) | n = 65 → `xgboost-feedback-65ev-…` |
| Gate | champion AUC **0.50** → challenger AUC **1.00** |
| Riesgo del patrón nuevo (antes → después) | 0.00 → **0.9813** |
| Riesgo del legítimo (después) | 0.0022 |

**Hallazgos de ingeniería (documentar en la tesis):**
- **ADWIN y la varianza del stream:** con errores alternados 1,0,1,0 (media 0.5) ADWIN *no*
  detecta en 200 muestras — la varianza alta eleva su umbral de corte (ε depende de σ²). Con
  ráfagas de error sostenido (campaña de ataque real) detecta en ~23 eventos. Consistente con
  Bifet & Gavaldà (2007).
- **`min_child_weight` en feedback pequeño:** con pocos positivos, XGBoost (default
  `min_child_weight=1`) no alcanza el hessiano mínimo y produce un modelo constante
  (AUC 0.5). Se fija `min_child_weight=0` para el retrainer.
- **El gate debe ser estricto (`>`):** con `>=`, un challenger constante (AUC 0.5) empataba a
  la heurística y se promovía un modelo inútil. El experimento del gate laxo se detectó por el
  test e2e antes de llegar a la demo.

**Alcance honesto:** el reentrenamiento runtime usa el feedback etiquetado acumulado; la
validez científica de la adaptación (recuperación ante drift inducido a escala) se midió en el
experimento F4 offline (drift_timeline). Este loop demuestra la *ingeniería* MLOps de punta a
punta exigida por el OE3.

**Reproducción:** `backend/tests/test_adaptive.py::test_drift_triggers_champion_challenger_promotion`.
