# Techo de aprendizaje por régimen de drift (D4)

**Fecha de medición:** 2026-08-17
**Dimensión:** D4 · Recuperación ante drift
**Corrección:** F8 de `research/docs/bitacora-correcciones-2026-08-17.md` (antes solo imprimía a stdout)
**Comando:**

```bash
python -m research.ml.adaptive.rule_ceiling --seeds 42,7,2026 --rule-shift independent --out research/docs/experiments/2026-08-17-techo-oracle-independent
```

El objetivo del `TR` es **relativo**: exige volver al 95 % del AUPRC previo al drift. Este diagnóstico entrena un modelo **oracle** sobre datos puros del régimen posterior —con hasta el doble de muestras de las que ve la capa adaptativa— y compara su AUPRC con ese objetivo. Si el oracle tampoco llega, era inalcanzable **por construcción del generador** y el `TR` deja de medir capacidad de adaptación.

---

## 1. Resultados

| Generador | Semilla | Train del oracle | AUPRC pre-drift | Objetivo (95 %) | Oracle medio | **Oracle máx.** | ¿Alcanzable? |
|---|---|---|---|---|---|---|---|
| `independent` | 42 | 6 000 | 0,9211 | **0,8750** | 0,7129 | **0,7702** | **NO** |
| `independent` | 42 | 9 000 | 0,9211 | **0,8750** | 0,7264 | **0,7835** | **NO** |
| `independent` | 42 | 12 000 | 0,9211 | **0,8750** | 0,7568 | **0,8016** | **NO** |
| `independent` | 7 | 6 000 | 0,3795 | **0,3605** | 0,5023 | **0,6533** | sí |
| `independent` | 7 | 9 000 | 0,3795 | **0,3605** | 0,5344 | **0,6662** | sí |
| `independent` | 7 | 12 000 | 0,3795 | **0,3605** | 0,5434 | **0,6914** | sí |
| `independent` | 2026 | 6 000 | 0,7290 | **0,6925** | 0,6653 | **0,7657** | sí |
| `independent` | 2026 | 9 000 | 0,7290 | **0,6925** | 0,6434 | **0,7545** | sí |
| `independent` | 2026 | 12 000 | 0,7290 | **0,6925** | 0,7175 | **0,7548** | sí |

## 2. Resumen por generador

| Generador | Filas alcanzables |
|---|---|
| `independent` | 6 de 9 |

Datos crudos: [`2026-08-17-techo-oracle-independent.csv`](2026-08-17-techo-oracle-independent.csv).
