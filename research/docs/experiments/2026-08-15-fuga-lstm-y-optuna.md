# Tres fugas de información en el grupo de control — antes y después (D3)

**Fecha de medición:** 2026-08-15
**Dimensión:** D3 · Desempeño predictivo
**Comando:**

```bash
python -m research.ml.train --models xgb,ae,lstm \
  --csv research/data/raw/rba/rba-dataset.csv --target is_attack_ip --nrows 300000 \
  --out backend/app/data/model_metrics.json
```

Semillas fijas: XGBoost `random_state=42` y Optuna `TPESampler(seed=42)`; PyTorch
`manual_seed(42)`; SMOTE `random_state=42`. 300 000 eventos del RBA, corte temporal 80/20
(240 000 train → 435 072 tras SMOTE · 60 000 test, tasa de positivos 0,0865).

---

## 1. Las tres fugas

El documento declara «particionado temporal sin fuga, z-score ajustado solo en train y SMOTE
solo en train». El código incumplía las tres cosas, en tres sitios distintos.

### F1 · La rama LSTM no compartía protocolo con los otros dos

`research/ml/train.py::run_lstm` hacía:

```python
feats["rtt_ms"] = feats["rtt_ms"].fillna(feats["rtt_ms"].median())   # mediana de TODO
feats[FEATURE_COLS] = StandardScaler().fit_transform(feats[FEATURE_COLS])  # fit sobre TODO
x_seq, y = build_sequences(...)      # reordena por user_id
cut = int(len(x_seq) * 0.8)          # ...así que este corte NO es temporal
```

Tres defectos encadenados: la mediana y el escalado se ajustaban sobre train + test, y el corte
80/20 caía sobre secuencias **ordenadas por usuario**, no por tiempo. Además no pasaba por
`prepare_dataset`, así que era el único de los tres modelos sin SMOTE. La comparación entre
baselines no medía lo mismo en los tres casos.

**Corrección:** `build_sequences()` devuelve ahora la posición del evento clasificado, lo que
permite aplicar el mismo corte temporal que usan XGBoost y Autoencoder. La ventana solo mira
hacia atrás, así que una secuencia de test puede contener historia de train —que es lo correcto,
en producción esa historia existe— pero nunca eventos futuros.

### F2 · La imputación de la mediana filtraba para los TRES modelos

`build_feature_matrix()` hacía `x["rtt_ms"].fillna(x["rtt_ms"].median())` sobre el frame
completo, **antes** del corte temporal. No era un problema del LSTM: XGBoost y Autoencoder
heredaban la misma mediana contaminada con el tramo de test.

**Corrección:** `impute_median()` en `preprocess.py`, ajustada solo con train y aplicada dentro
de `prepare_dataset`. `build_feature_matrix(..., impute=False)` es ahora el camino sin fuga.

### F3 · Optuna se tuneaba contra una validación sintética

La más grave, y la que ningún test habría delatado sin mirar la salida:

```
[xgboost] tuneo Optuna: mejor AUPRC(val)=1.0000
```

`prepare_dataset` aplicaba SMOTE al train y **después** `tune_xgb` partía ese train ya
sintetizado para sacar su holdout de validación. Resultado: la validación contenía
interpolaciones generadas a partir de puntos que estaban en el sub-train. Un AUPRC de
validación de **1,0000** con un AUPRC real de 0,19 es la firma exacta de esa fuga. Los
hiperparámetros del modelo se estaban eligiendo contra una señal sin significado.

**Corrección:** `Dataset` expone `x_train_raw` / `y_train_raw` sin sintetizar; `tune_xgb`
recibe ese train limpio y aplica SMOTE **dentro**, después de separar su holdout. El AUPRC de
validación cae de 1,0000 a **0,2033**, coherente con el 0,1943 de test.

## 2. Antes y después

| Modelo | Métrica | Antes | Después | Δ |
|---|---|---|---|---|
| **XGBoost** | AUPRC | 0,1973 | **0,1943** | −0,0030 |
| | AUC-ROC | 0,6988 | **0,7246** | +0,0258 |
| | F1 | 0,2075 | **0,2822** | +0,0747 |
| | recall@FPR≤1 % | 0,0228 | 0,0183 | −0,0045 |
| | AUPRC de validación (Optuna) | **1,0000** (fugado) | **0,2033** | — |
| **Autoencoder** | AUPRC | 0,1088 | **0,0913** | −0,0175 |
| | AUC-ROC | 0,5640 | **0,5250** | −0,0390 |
| **LSTM** | AUPRC | 0,1238 | **0,2196** | **+0,0958** |
| | AUC-ROC | 0,6403 | **0,7319** | +0,0916 |
| | F1 | 0,1996 | **0,2848** | +0,0852 |
| | recall@FPR≤1 % | 0,0250 | **0,0509** | +0,0259 |

## 3. Lectura: el ranking del grupo de control se invierte

| Antes (protocolos distintos) | Después (protocolo homogéneo) |
|---|---|
| XGBoost 0,1973 > LSTM 0,1238 > Autoencoder 0,1088 | **LSTM 0,2196 > XGBoost 0,1943 > Autoencoder 0,0913** |

El LSTM no mejoró porque se le quitara una ventaja: mejoró porque **antes se le medía peor**.
Se le evaluaba sobre un corte por usuario y sin el balanceo que sí recibían los otros dos. Una
vez igualado el protocolo, el modelo secuencial aprovecha la historia por usuario y supera al
tabular en AUPRC y en recall a FPR fija (0,0509 frente a 0,0183, casi el triple de fraude
detectado al mismo coste de falsos positivos).

**Esto obliga a justificar por qué el modelo servido sigue siendo XGBoost**, y la razón no es
predictiva sino operativa:

1. **Explicabilidad (D6):** XGBoost da SHAP exacto por TreeSHAP nativo, con la identidad
   `sigmoid(base + Σφ) = risk` verificada por test. Un LSTM exigiría KernelSHAP o DeepSHAP:
   aproximado y órdenes de magnitud más lento, incompatible con el P95 < 100 ms de D5.
2. **Contrato de la API:** `/score` puntúa **un evento aislado**. El LSTM necesita los últimos
   10 accesos del usuario, es decir, un feature store en línea que el alcance declara fuera.
3. **Latencia (D5):** un árbol de decisión sobre 6 features frente a una pasada secuencial.

Es un resultado honesto y defendible: el mejor modelo del banco de pruebas no es siempre el
desplegable, y la tesis mide **el sistema**, no un algoritmo. Conviene que el Capítulo V lo
discuta de frente en vez de dejar que lo pregunte el jurado.

## 4. El umbral 0,5 no es el punto de operación

Las matrices de confusión (ahora servidas por `/metrics/models` y graficadas en la consola)
dejan ver algo que los escalares escondían:

| Modelo | VN | FP | FN | VP |
|---|---|---|---|---|
| XGBoost | 40 542 | 14 270 | 1 992 | 3 196 |
| Autoencoder | 54 810 | 2 | 5 188 | **0** |
| LSTM | 41 309 | 13 503 | 2 085 | 3 103 |

Sobre 60 000 eventos de test con 5 188 fraudes:

- XGBoost y LSTM marcan ~23 % de los legítimos como fraude en el umbral 0,5. Es esperable:
  **entrenados con SMOTE, su probabilidad está calibrada para una prior del 50 %**, no para la
  del 8,65 % real. Por eso el indicador operativo declarado es `recall@FPR ≤ 1 %` y los umbrales
  de producción son 0,4 / 0,7, no 0,5.
- El Autoencoder detecta **cero** fraudes en el umbral 0,5 (F1 = 0): su score es el error de
  reconstrucción normalizado por min-max, que casi nunca supera 0,5. Su AUPRC de 0,0913 sigue
  siendo informativo como ordenación, pero cualquier lectura de su F1 o su recall en 0,5 es
  ruido y no debe citarse.

## 5. Qué queda fijado por tests

`research/tests/test_preprocess.py` (12 pruebas, `python -m pytest research/tests -q`) clava
cada regla: el corte temporal conserva el orden y toma el tramo más reciente; `scale()` e
`impute_median()` usan solo estadísticos de train; SMOTE nunca toca test y no hace nada sin
positivos suficientes; `prepare_dataset` expone el train sin sintetizar para el tuneo; la
codificación por frecuencia asigna 0 a las categorías no vistas; `evaluate()` devuelve solo
escalares y `curves()` cuadra la matriz de confusión con el total.

## 6. Archivos tocados

`research/ml/data/preprocess.py` · `research/ml/data/features.py` · `research/ml/models/lstm.py`
· `research/ml/models/baseline_xgb.py` · `research/ml/train.py` · `research/ml/metrics.py` ·
`backend/app/schemas/metrics.py` · `frontend/lib/api.ts` ·
`frontend/components/dashboard/model-curves.tsx` ·
`frontend/components/dashboard/model-quality.tsx` · `research/tests/test_preprocess.py`
