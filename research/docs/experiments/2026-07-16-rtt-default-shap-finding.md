# 2026-07-16 — Hallazgo vía SHAP: el default de RTT invertía el ranking de riesgo

**Contexto.** Modelo servido `xgboost-is_attack_ip-tuned-1.0.0`. Un test de sanidad
(`test_suspicious_scores_higher`) falló al ejecutarse con el artefacto real cargado: un evento
obviamente sospechoso (RU sobre cuenta PE, dispositivo nuevo, 3 AM) puntuaba **más bajo**
(0.0866) que uno legítimo (PE, 14 h, dispositivo conocido: 0.1028).

**Diagnóstico (con `/score/explain`, TreeSHAP).** Cuando el evento no traía `rtt_ms`, el puente
`features.py` imputaba un default fabricado (`RTT_DEFAULT = 100.0`). SHAP mostró que esa
feature dominaba la predicción con contribuciones de −1.93 (legit) y −2.43 (sospechoso) en
log-odds — el modelo aprendió el RTT como su señal más fuerte (la latencia de la
infraestructura atacante es distintiva en el RBA), y el valor inventado de 100 ms se leía como
evidencia fuerte de benignidad, aplastando a `country_mismatch`, `is_new_device` e `is_night`.

**Corrección.** RTT ausente ahora se pasa como `NaN` (manejo nativo de missing de XGBoost, que
enruta por la dirección default aprendida) en vez de fabricar un valor.

| Escenario | risk (RTT=100 fabricado) | risk (RTT=NaN) |
|---|---|---|
| Legítimo (PE, 14 h, dispositivo conocido) | 0.1028 | **0.0729** |
| Sospechoso (RU→PE, nuevo, 3 AM) | 0.0866 ❌ invertido | **0.6198** ✅ |

Barrido de RTT explícito (el ranking correcto se recupera también en los extremos):
`rtt=5 → 0.009/0.017 · rtt=1000 → 0.181/0.329 · rtt=3000 → 0.073/0.620` (legit/susp).

**Lectura para la tesis (OE4, dimensión de toma de decisiones).** Caso concreto donde la
explicabilidad SHAP no solo justifica una decisión al analista, sino que **detectó un defecto
de ingeniería de features en producción**: la explicación reveló que la evidencia dominante era
un valor imputado, no una señal real del evento. Ejemplo directo de la utilidad operativa de la
interpretabilidad en un sistema desplegado.

**Reproducción.** `backend/tests/test_features.py::test_missing_rtt_maps_to_nan` y
`test_scoring.py::test_suspicious_scores_higher` con el artefacto presente.
