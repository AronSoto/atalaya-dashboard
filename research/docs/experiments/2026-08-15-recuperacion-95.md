# Palancas de reentrenamiento y recuperación al 95% (D4)

**Fecha de medición:** 2026-08-15  
**Semillas:** 42, 7, 2026  
**Comando:** `python -m research.ml.adaptive.recovery_sweep --rule-shift independent`

`TR` es el indicador de la matriz: eventos entre el drift y el primer punto con
`AUPRC ≥ 95%` del nivel pre-drift. «no» = el objetivo nunca se alcanza.

## Resumen por configuración

| Configuración | Palanca | Semillas con TR finito | AUPRC máx. post-drift (por semilla) |
|---|---|---|---|
| baseline | — | **1/3** | 42: 0.790 · 7: 0.056 · 2026: 0.755 |
| acumulativo-post-drift | 1 | **1/3** | 42: 0.790 · 7: 0.056 · 2026: 0.755 |
| histórico completo | 1 | **0/3** | 42: 0.275 · 7: 0.266 · 2026: 0.286 |
| ventana 2000 | 2 | **2/3** | 42: 0.752 · 7: 0.602 · 2026: 0.766 |
| ventana 5000 | 2 | **1/3** | 42: 0.758 · 7: 0.060 · 2026: 0.753 |
| ventana 10000 | 2 | **1/3** | 42: 0.804 · 7: 0.178 · 2026: 0.725 |
| 4 reentrenos (fresh, w2000) | 3 | **1/3** | 42: 0.805 · 7: 0.542 · 2026: 0.683 |
| 4 reentrenos (acumulativo, w2000) | 3 | **1/3** | 42: 0.800 · 7: 0.091 · 2026: 0.758 |
| ponderado ×5 | 4 | **0/3** | 42: 0.464 · 7: 0.057 · 2026: 0.488 |
| ponderado ×20 | 4 | **1/3** | 42: 0.597 · 7: 0.493 · 2026: 0.585 |
| ponderado ×20 + 4 reentrenos | 3+4 | **0/3** | 42: 0.673 · 7: 0.088 · 2026: 0.614 |

## Detalle

| Configuración | Semilla | AUPRC pre | Objetivo 95 % | AUPRC máx. post | TR (eventos) | Reentrenos |
|---|---|---|---|---|---|---|
| baseline | 42 | 0.9211 | 0.8750 | 0.7901 | no | 1 |
| baseline | 7 | 0.3795 | 0.3605 | 0.0557 | no | 1 |
| baseline | 2026 | 0.7290 | 0.6925 | 0.7546 | 8000 | 1 |
| acumulativo-post-drift | 42 | 0.9211 | 0.8750 | 0.7901 | no | 1 |
| acumulativo-post-drift | 7 | 0.3795 | 0.3605 | 0.0557 | no | 1 |
| acumulativo-post-drift | 2026 | 0.7290 | 0.6925 | 0.7546 | 8000 | 1 |
| histórico completo | 42 | 0.9211 | 0.8750 | 0.2751 | no | 1 |
| histórico completo | 7 | 0.3795 | 0.3605 | 0.2658 | no | 2 |
| histórico completo | 2026 | 0.7290 | 0.6925 | 0.2860 | no | 1 |
| ventana 2000 | 42 | 0.9211 | 0.8750 | 0.7522 | no | 1 |
| ventana 2000 | 7 | 0.3892 | 0.3697 | 0.6015 | 4000 | 2 |
| ventana 2000 | 2026 | 0.7290 | 0.6925 | 0.7658 | 7000 | 1 |
| ventana 5000 | 42 | 0.9211 | 0.8750 | 0.7582 | no | 1 |
| ventana 5000 | 7 | 0.3817 | 0.3626 | 0.0602 | no | 1 |
| ventana 5000 | 2026 | 0.7290 | 0.6925 | 0.7531 | 8000 | 1 |
| ventana 10000 | 42 | 0.9211 | 0.8750 | 0.8038 | no | 1 |
| ventana 10000 | 7 | 0.3795 | 0.3605 | 0.1783 | no | 1 |
| ventana 10000 | 2026 | 0.7290 | 0.6925 | 0.7245 | 12000 | 1 |
| 4 reentrenos (fresh, w2000) | 42 | 0.9211 | 0.8750 | 0.8046 | no | 4 |
| 4 reentrenos (fresh, w2000) | 7 | 0.3868 | 0.3675 | 0.5425 | 2000 | 4 |
| 4 reentrenos (fresh, w2000) | 2026 | 0.7290 | 0.6925 | 0.6831 | no | 4 |
| 4 reentrenos (acumulativo, w2000) | 42 | 0.9211 | 0.8750 | 0.8003 | no | 4 |
| 4 reentrenos (acumulativo, w2000) | 7 | 0.3923 | 0.3727 | 0.0908 | no | 4 |
| 4 reentrenos (acumulativo, w2000) | 2026 | 0.7290 | 0.6925 | 0.7584 | 8000 | 4 |
| ponderado ×5 | 42 | 0.9211 | 0.8750 | 0.4636 | no | 1 |
| ponderado ×5 | 7 | 0.3795 | 0.3605 | 0.0565 | no | 1 |
| ponderado ×5 | 2026 | 0.7290 | 0.6925 | 0.4885 | no | 1 |
| ponderado ×20 | 42 | 0.9211 | 0.8750 | 0.5968 | no | 1 |
| ponderado ×20 | 7 | 0.3795 | 0.3605 | 0.4934 | 9000 | 2 |
| ponderado ×20 | 2026 | 0.7290 | 0.6925 | 0.5853 | no | 1 |
| ponderado ×20 + 4 reentrenos | 42 | 0.9211 | 0.8750 | 0.6732 | no | 4 |
| ponderado ×20 + 4 reentrenos | 7 | 0.3852 | 0.3660 | 0.0882 | no | 4 |
| ponderado ×20 + 4 reentrenos | 2026 | 0.7290 | 0.6925 | 0.6142 | no | 4 |
