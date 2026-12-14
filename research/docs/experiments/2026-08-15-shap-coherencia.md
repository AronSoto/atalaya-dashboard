# Porcentaje de explicaciones SHAP coherentes (D6)

**Fecha de medición:** 2026-08-15  
**Modelo:** `xgboost-is_attack_ip-scale_pos_weight-freq-1.1.0` (8 features)  
**Comando:** `python -m research.ml.shap_coherence --n-events 2000 --tolerance 0.001 --seed 42`

Se verifica la identidad de TreeSHAP sobre eventos del tramo de **test** —el que
el modelo no vio al entrenar—, que es donde la explicación tiene valor real:

```
sigmoid(base_value + Σ φ_j) == risk_score
```

Si se cumple, la explicación que ve el administrador suma exactamente el puntaje
con el que el sistema decidió permitir, verificar o bloquear. No es una
aproximación posterior ni una narrativa construida aparte.

| Magnitud | Valor |
|---|---|
| Eventos evaluados | 2 000 |
| Tolerancia | 0.001 |
| Coherentes | 2 000 |
| **% coherentes** | **100.00 %** |
| Diferencia absoluta media | 6.53e-08 |
| Diferencia absoluta máxima | 3.87e-07 |

La diferencia residual es error de coma flotante, no de método: TreeSHAP es
exacto para modelos de árboles, a diferencia de KernelSHAP, que es una
aproximación por muestreo. Es la razón por la que el modelo servido es tabular
(ver `2026-08-15-fuga-lstm-y-optuna.md` §3).
