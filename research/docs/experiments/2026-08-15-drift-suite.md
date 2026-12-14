# Batería multi-escenario de drift — TDD y Tdet (D1)

**Fecha de medición:** 2026-08-15  
**Semillas:** 42, 7, 2026  
**Eventos por corrida:** 30 000  
**Comando:** `python -m research.ml.adaptive.drift_suite`

El modelo se entrena una sola vez sobre el 20 % inicial y no se reentrena: D1 mide
detección, no adaptación. ADWIN se reinicia tras cada alerta para poder detectar los
cambios siguientes del escenario recurrente.

## Indicadores globales

- **TDD = 76.7 %** (23 detectados / 30 inducidos)
- **Tdet = 1 023 ± 886 eventos** (media ± desviación de los detectados)

## Escenario × semilla

| Escenario | Semilla | Cambios inducidos (Di) | Detectados (Dd) | TDD | Tdet (eventos) |
|---|---|---|---|---|---|
| abrupt_concept | 42 | 1 | 1 | 100 % | 2871 |
| abrupt_concept | 7 | 1 | 1 | 100 % | 1527 |
| abrupt_concept | 2026 | 1 | 1 | 100 % | 439 |
| gradual_concept | 42 | 1 | 1 | 100 % | 2935 |
| gradual_concept | 7 | 1 | 1 | 100 % | 1879 |
| gradual_concept | 2026 | 1 | 1 | 100 % | 1303 |
| recurrent_concept | 42 | 3 | 1 | 33 % | 2871 |
| recurrent_concept | 7 | 3 | 3 | 100 % | 1527 · 623 · 935 |
| recurrent_concept | 2026 | 3 | 3 | 100 % | 439 · 751 · 295 |
| abrupt_covariate | 42 | 1 | 1 | 100 % | 119 |
| abrupt_covariate | 7 | 1 | 0 | 0 % | no detectado |
| abrupt_covariate | 2026 | 1 | 1 | 100 % | 727 |
| gradual_covariate | 42 | 1 | 1 | 100 % | 951 |
| gradual_covariate | 7 | 1 | 0 | 0 % | no detectado |
| gradual_covariate | 2026 | 1 | 1 | 100 % | 951 |
| recurrent_covariate | 42 | 3 | 3 | 100 % | 119 · 175 · 39 |
| recurrent_covariate | 7 | 3 | 0 | 0 % | no detectado |
| recurrent_covariate | 2026 | 3 | 3 | 100 % | 727 · 303 · 1031 |

## TDD y Tdet por escenario

| Escenario | Di | Dd | TDD | Tdet medio | Desv. |
|---|---|---|---|---|---|
| abrupt_concept | 3 | 3 | 100.0 % | 1 612 | 1 218 |
| gradual_concept | 3 | 3 | 100.0 % | 2 039 | 828 |
| recurrent_concept | 9 | 7 | 77.8 % | 1 063 | 892 |
| abrupt_covariate | 3 | 2 | 66.7 % | 423 | 430 |
| gradual_covariate | 3 | 2 | 66.7 % | 951 | 0 |
| recurrent_covariate | 9 | 6 | 66.7 % | 399 | 394 |

Datos crudos: `drift_suite_raw.csv` (una fila por cambio inducido).
