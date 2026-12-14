# docs — Evidencia que alimenta el documento de tesis

```
docs/
├── architecture/    # diagramas C4 + UML + ERD (fuente .mmd/.puml y render .png/.svg)
└── experiments/     # tablas y resultados FECHADOS → van al Capítulo IV
```

> **Regla de oro:** cada experimento exporta su tabla o figura aquí, con fecha, el comando
> exacto que la generó y la semilla. El documento se redacta sobre evidencia ya generada,
> nunca al revés. Sin evidencia exportada, el experimento no existe para la tesis.

## Índice de evidencia por dimensión

| Dim | Indicador | Documento |
|---|---|---|
| D1 | TDD, Tdet | `2026-08-15-drift-suite.md` + `drift_suite_raw.csv` |
| D2 | TPM, Tad | `2026-08-15-mlflow-runtime.md` · `2026-07-17-runtime-mlops-loop.md` |
| D3 | AUPRC, AUC-ROC, F1, recall@FPR | `2026-08-15-fuga-lstm-y-optuna.md` |
| D4 | TR | `2026-08-15-tr-umbral-95.md` · `2026-08-15-d4-analisis-recuperacion.md` · `2026-08-15-recuperacion-95*.md` |
| D5 | LP95, TH | `f6_load_test.md` (2026-06-01, **obsoleto**) → reemplazo pendiente |
| D6 | SHAP, ISA | `2026-07-16-rtt-default-shap-finding.md` · ISA pendiente |

Los `.csv` de esta carpeta están exceptuados del `*.csv` global del `.gitignore`: son
evidencia versionada, no datos regenerables.
