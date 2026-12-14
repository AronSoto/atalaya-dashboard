# Techo de aprendizaje por régimen de drift (D4)

**Fecha de medición:** 2026-08-17
**Dimensión:** D4 · Recuperación ante drift
**Corrección:** F8 de `research/docs/bitacora-correcciones-2026-08-17.md` (antes solo imprimía a stdout)
**Comando:**

```bash
python -m research.ml.adaptive.rule_ceiling --seeds 42,7,2026 --rule-shift sign_flip --out research/docs/experiments/2026-08-17-techo-oracle-sign_flip
```

El objetivo del `TR` es **relativo**: exige volver al 95 % del AUPRC previo al drift. Este diagnóstico entrena un modelo **oracle** sobre datos puros del régimen posterior —con hasta el doble de muestras de las que ve la capa adaptativa— y compara su AUPRC con ese objetivo. Si el oracle tampoco llega, era inalcanzable **por construcción del generador** y el `TR` deja de medir capacidad de adaptación.

---

## 1. Resultados

| Generador | Semilla | Train del oracle | AUPRC pre-drift | Objetivo (95 %) | Oracle medio | **Oracle máx.** | ¿Alcanzable? |
|---|---|---|---|---|---|---|---|
| `sign_flip` | 42 | 6 000 | 0,8958 | **0,8510** | 0,7470 | **0,9171** | sí |
| `sign_flip` | 42 | 9 000 | 0,8958 | **0,8510** | 0,7768 | **0,9044** | sí |
| `sign_flip` | 42 | 12 000 | 0,8958 | **0,8510** | 0,7828 | **0,8308** | **NO** |
| `sign_flip` | 7 | 6 000 | 0,3962 | **0,3764** | 0,5294 | **0,5685** | sí |
| `sign_flip` | 7 | 9 000 | 0,3962 | **0,3764** | 0,5411 | **0,5634** | sí |
| `sign_flip` | 7 | 12 000 | 0,3962 | **0,3764** | 0,5534 | **0,5613** | sí |
| `sign_flip` | 2026 | 6 000 | 0,7134 | **0,6778** | 0,6230 | **0,6931** | sí |
| `sign_flip` | 2026 | 9 000 | 0,7134 | **0,6778** | 0,6450 | **0,6800** | sí |
| `sign_flip` | 2026 | 12 000 | 0,7134 | **0,6778** | 0,6817 | **0,7238** | sí |

## 2. Resumen por generador

| Generador | Filas alcanzables |
|---|---|
| `sign_flip` | 8 de 9 |

Datos crudos: [`2026-08-17-techo-oracle-sign_flip.csv`](2026-08-17-techo-oracle-sign_flip.csv).
