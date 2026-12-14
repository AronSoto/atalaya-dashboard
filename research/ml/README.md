# ml — Entrenamiento y experimentos

Código de Machine Learning (separado de la API). Alimenta las dimensiones D1–D4 de la matriz
de consistencia; el puente con la tesis está en `.claude/01-TESIS.md` (documento local).

```
research/
├── ml/
│   ├── data/        load · features (+ codificación por frecuencia) · preprocess · drift_injection · synthetic
│   ├── models/      baseline_xgb · lstm · autoencoder
│   ├── adaptive/    drift_monitor · experiment (D4) · drift_suite (D1) · recovery_sweep · rule_ceiling
│   ├── train.py     los 3 baselines del grupo de control + MLflow (D3)
│   ├── metrics.py   evaluate() escalares · curves() PR/ROC + matriz de confusión
│   └── export_model.py · export_users_dataset.py
└── tests/           pruebas del pipeline de datos (reglas anti-fuga)
```

## Comandos

```bash
# D3 · grupo de control sobre el RBA real
python -m research.ml.train --models xgb,ae,lstm \
    --csv research/data/raw/rba/rba-dataset.csv --target is_attack_ip --nrows 300000 \
    --out backend/app/data/model_metrics.json

# añade freq(c)=n_c/N para país, dispositivo, navegador, SO y ASN (ajustada solo en train)
python -m research.ml.train --models xgb --freq-encoding ...

# D4 · experimento estático vs. adaptativo (artefacto que consume la consola)
python -m research.ml.adaptive.experiment --seed 42 --out backend/app/data/drift_timeline.json

# D1 · batería multi-escenario (TDD y Tdet)
python -m research.ml.adaptive.drift_suite --seeds 42,7,2026

# modelo servido en /score
python -m research.ml.export_model --csv research/data/raw/rba/rba-dataset.csv --nrows 1000000

# D4 · los DOS generadores de drift + techo oracle, en un solo documento comparativo (F11)
python -m research.ml.adaptive.experiment --both --seeds 42,7,2026

# D3 · mide el artefacto YA servido sobre su tramo de test (respalda la cifra citada, F6)
python -m research.ml.evaluate_served --csv research/data/raw/rba/rba-dataset.csv --nrows 1000000

# D6 · encuesta del Anexo 2: ISA, alfa de Cronbach y contraste de HE4 (F10)
python -m research.ml.survey_stats --csv research/data/survey_responses.csv

# trazabilidad · extracto versionable del store de MLflow (F2)
python -m research.ml.export_mlruns_summary

# rutas relativas en mlruns/, para que el store sea portable entre máquinas (F4)
python -m research.ml.mlruns_portable ; python -m research.ml.mlruns_portable --check

# pruebas del pipeline de datos
python -m pytest research/tests -q
```

## Reglas anti-fuga (no negociables)

El split es **temporal**; la **imputación**, el **escalado** y la **codificación por
frecuencia** se ajustan **solo con train**; **SMOTE solo en train** y **después** de separar
cualquier holdout de validación. Sintetizar antes del corte mete interpolaciones del train
dentro de la validación: el AUPRC de validación sube a 1.0 y el tuneo deja de significar nada.

Instalación de dependencias ML:

```powershell
pip install -r ../../backend/requirements-ml.txt
```
