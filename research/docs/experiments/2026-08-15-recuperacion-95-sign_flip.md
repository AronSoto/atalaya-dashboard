# Palancas de reentrenamiento y recuperación al 95% (D4)

**Fecha de medición:** 2026-08-15  
**Semillas:** 42, 7, 2026  
**Generador de la regla post-drift:** `sign_flip`  
**Comando:** `python -m research.ml.adaptive.recovery_sweep --rule-shift sign_flip`

`TR` es el indicador de la matriz: eventos entre el drift y el primer punto con
`AUPRC ≥ 95%` del nivel pre-drift. «no» = el objetivo nunca se alcanza.

## Resumen por configuración

| Configuración | Palanca | Semillas con TR finito | AUPRC máx. post-drift (por semilla) |
|---|---|---|---|
| baseline | — | **2/3** | 42: 0.904 · 7: 0.560 · 2026: 0.670 |
| acumulativo-post-drift | 1 | **2/3** | 42: 0.904 · 7: 0.560 · 2026: 0.670 |
| histórico completo | 1 | **1/3** | 42: 0.549 · 7: 0.494 · 2026: 0.583 |
| ventana 2000 | 2 | **3/3** | 42: 0.885 · 7: 0.539 · 2026: 0.684 |
| ventana 5000 | 2 | **3/3** | 42: 0.888 · 7: 0.550 · 2026: 0.693 |
| ventana 10000 | 2 | **3/3** | 42: 0.860 · 7: 0.574 · 2026: 0.727 |
| 4 reentrenos (fresh, w2000) | 3 | **1/3** | 42: 0.806 · 7: 0.568 · 2026: 0.668 |
| 4 reentrenos (acumulativo, w2000) | 3 | **2/3** | 42: 0.888 · 7: 0.572 · 2026: 0.677 |
| ponderado ×5 | 4 | **1/3** | 42: 0.669 · 7: 0.525 · 2026: 0.646 |
| ponderado ×20 | 4 | **1/3** | 42: 0.733 · 7: 0.554 · 2026: 0.649 |
| ponderado ×20 + 4 reentrenos | 3+4 | **1/3** | 42: 0.761 · 7: 0.543 · 2026: 0.660 |

## Detalle

| Configuración | Semilla | AUPRC pre | Objetivo 95 % | AUPRC máx. post | TR (eventos) | Reentrenos |
|---|---|---|---|---|---|---|
| baseline | 42 | 0.8958 | 0.8510 | 0.9038 | 9000 | 1 |
| baseline | 7 | 0.3962 | 0.3764 | 0.5596 | 9000 | 1 |
| baseline | 2026 | 0.7134 | 0.6778 | 0.6705 | no | 1 |
| acumulativo-post-drift | 42 | 0.8958 | 0.8510 | 0.9038 | 9000 | 1 |
| acumulativo-post-drift | 7 | 0.3962 | 0.3764 | 0.5596 | 9000 | 1 |
| acumulativo-post-drift | 2026 | 0.7134 | 0.6778 | 0.6705 | no | 1 |
| histórico completo | 42 | 0.8958 | 0.8510 | 0.5487 | no | 1 |
| histórico completo | 7 | 0.3962 | 0.3764 | 0.4938 | 9000 | 1 |
| histórico completo | 2026 | 0.7134 | 0.6778 | 0.5825 | no | 1 |
| ventana 2000 | 42 | 0.8958 | 0.8510 | 0.8854 | 9000 | 1 |
| ventana 2000 | 7 | 0.3962 | 0.3764 | 0.5395 | 5000 | 1 |
| ventana 2000 | 2026 | 0.7134 | 0.6778 | 0.6843 | 12000 | 1 |
| ventana 5000 | 42 | 0.8958 | 0.8510 | 0.8880 | 9000 | 1 |
| ventana 5000 | 7 | 0.3962 | 0.3764 | 0.5499 | 8000 | 1 |
| ventana 5000 | 2026 | 0.7134 | 0.6778 | 0.6933 | 9000 | 1 |
| ventana 10000 | 42 | 0.8958 | 0.8510 | 0.8601 | 11000 | 1 |
| ventana 10000 | 7 | 0.3962 | 0.3764 | 0.5737 | 13000 | 1 |
| ventana 10000 | 2026 | 0.7134 | 0.6778 | 0.7266 | 12000 | 1 |
| 4 reentrenos (fresh, w2000) | 42 | 0.8958 | 0.8510 | 0.8061 | no | 4 |
| 4 reentrenos (fresh, w2000) | 7 | 0.3962 | 0.3764 | 0.5683 | 5000 | 4 |
| 4 reentrenos (fresh, w2000) | 2026 | 0.7134 | 0.6778 | 0.6678 | no | 4 |
| 4 reentrenos (acumulativo, w2000) | 42 | 0.8958 | 0.8510 | 0.8885 | 9000 | 4 |
| 4 reentrenos (acumulativo, w2000) | 7 | 0.3962 | 0.3764 | 0.5719 | 5000 | 4 |
| 4 reentrenos (acumulativo, w2000) | 2026 | 0.7134 | 0.6778 | 0.6769 | no | 4 |
| ponderado ×5 | 42 | 0.8958 | 0.8510 | 0.6688 | no | 1 |
| ponderado ×5 | 7 | 0.3962 | 0.3764 | 0.5248 | 9000 | 1 |
| ponderado ×5 | 2026 | 0.7134 | 0.6778 | 0.6460 | no | 1 |
| ponderado ×20 | 42 | 0.8958 | 0.8510 | 0.7330 | no | 1 |
| ponderado ×20 | 7 | 0.3962 | 0.3764 | 0.5545 | 9000 | 1 |
| ponderado ×20 | 2026 | 0.7134 | 0.6778 | 0.6495 | no | 1 |
| ponderado ×20 + 4 reentrenos | 42 | 0.8958 | 0.8510 | 0.7612 | no | 4 |
| ponderado ×20 + 4 reentrenos | 7 | 0.3962 | 0.3764 | 0.5430 | 5000 | 4 |
| ponderado ×20 + 4 reentrenos | 2026 | 0.7134 | 0.6778 | 0.6604 | no | 4 |
