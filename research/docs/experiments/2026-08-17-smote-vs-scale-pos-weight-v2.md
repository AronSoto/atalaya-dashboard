# SMOTE vs. `scale_pos_weight`, re-medido sin la fuga hacia Optuna (D3)

**Fecha de medición:** 2026-08-17
**Dimensión:** D3 · Desempeño predictivo (preparación de datos)
**Supera a:** `2026-08-15-smote-vs-scale-pos-weight.md` §2, columna SMOTE
**Corrección:** F1 de `research/docs/bitacora-correcciones-2026-08-17.md`

**En una línea:** la ventaja de «2,3 veces» que el documento anterior atribuía a
`scale_pos_weight` en el punto de operación **era un artefacto de la fuga**. Corregida, las dos
ramas **empatan** en la configuración base; `scale_pos_weight` conserva una ventaja modesta en la
configuración que hoy se sirve. La decisión no cambia, pero el argumento que la sostiene sí.

---

## 1. El defecto

`research/ml/models/baseline_xgb.py:53-56` fija el contrato de `tune_xgb` de forma explícita
—«`x_train` debe venir SIN balancear»— porque la función aplica SMOTE **dentro**, después de
separar su holdout de validación. `export_model.py` lo violaba:

```python
94:  x_tr, x_te, y_tr, y_te = temporal_split(x, y, test_size=0.2)
95:  if use_smote:
96:      x_tr, y_tr = balance_smote(x_tr, y_tr)          # <-- sintetiza ANTES
...
102: best_params, best_val = tune_xgb(x_tr, y_tr, n_trials=args.trials, scale_pos_weight=spw)
     #                                ^ ya sintetizado, y sin use_smote=True
```

El `temporal_split` interno de `tune_xgb` partía entonces un conjunto que ya contenía
interpolaciones, así que puntos sintéticos derivados del sub-train caían en la validación. Los
hiperparámetros de la rama SMOTE se eligieron contra una señal contaminada.

Es la misma fuga que `2026-08-15-fuga-lstm-y-optuna.md` §1 documenta y corrige en `train.py`.
Quedó viva en `export_model.py`, que es un segundo camino hacia `tune_xgb`.

**Alcance del daño.** La rama por defecto `scale_pos_weight` nunca llama a `balance_smote`, así
que **el modelo servido, `model_metrics.json` y todas las cifras de D3 están limpios**. Lo
comprometido era únicamente la columna SMOTE de la tabla anterior.

## 2. La corrección

```python
x_tr, x_te, y_tr, y_te = temporal_split(x, y, test_size=0.2)
best_params, best_val = tune_xgb(
    x_tr,                      # crudo, como exige el contrato
    y_tr,
    n_trials=args.trials,
    seed=args.seed,
    scale_pos_weight=spw,
    use_smote=use_smote,       # el balanceo ocurre dentro, tras el holdout
)
x_fit, y_fit = balance_smote(x_tr, y_tr, ...) if use_smote else (x_tr, y_tr)
model = train_xgb(x_fit, y_fit, **best_params)
```

Queda fijado por un test de regresión, `test_export_model_tunes_on_unsynthesized_train`, que
espía la llamada y comprueba que `tune_xgb` recibe el train **crudo**: mismo número de filas que
el tramo temporal de entrenamiento (3 200 de 4 000 en el sintético), la misma proporción de
positivos que el conjunto original, y `use_smote=True` reenviado. Contra el código defectuoso
falla con `assert 6274 == 3200`.

## 3. Cómo se re-corrió

Misma semilla (42), mismos 10 trials, mismas 300 000 filas y el mismo corte temporal 80/20
(240 000 train · 60 000 test, 5 188 positivos) que la corrida original.

```bash
# configuración BASE (6 features) — la que produjo la tabla del 2026-08-15
python -m research.ml.export_model --csv research/data/raw/rba/rba-dataset.csv \
  --target is_attack_ip --nrows 300000 --trials 10 --seed 42 \
  --balance scale_pos_weight --no-freq-encoding --out <temporal>/f1-base-spw.joblib
python -m research.ml.export_model ... --balance smote --no-freq-encoding --out <temporal>/f1-base-smote.joblib

# configuración SERVIDA (8 features: 6 base + country_freq + asn_freq)
python -m research.ml.export_model ... --balance scale_pos_weight --out <temporal>/f1-spw.joblib
python -m research.ml.export_model ... --balance smote --out <temporal>/f1-smote.joblib
```

Dos precisiones sobre estos comandos, ambas relevantes para reproducir:

1. **`--out` es obligatorio para comparar.** El comando del documento anterior no lo lleva, así
   que cada corrida **sobrescribía `backend/app/artifacts/scorer.joblib`**, el modelo servido.
   Aquí los cuatro artefactos van a un directorio temporal y el modelo servido no se toca.
2. **Hay dos configuraciones porque el default cambió.** La codificación por frecuencia entró en
   `export_model.py` en el commit `cd5b504`, el mismo que publicó el documento anterior, y hoy es
   el comportamiento por defecto. La tabla del 2026-08-15 se midió con las 6 features base; el
   comando tal como está escrito allí ya no la reproduce. Por eso se re-corren las dos.

`--seed` es nuevo (antes las semillas estaban fijas en 42 dentro del código); con su valor por
defecto el comportamiento es idéntico al de la corrida original.

## 4. Configuración base (6 features) — comparable con la tabla anterior

| Métrica | `scale_pos_weight` 15-ago | `scale_pos_weight` 17-ago | SMOTE 15-ago (fugado) | **SMOTE 17-ago (corregido)** |
|---|---|---|---|---|
| AUPRC de validación (Optuna) | no se registró | 0,2033 | **1,0000** (medido hoy, §6) | **0,2034** |
| AUPRC | 0,19498 | **0,19498** | 0,19514 | **0,19514** |
| AUC-ROC | 0,7237 | **0,7237** | 0,7223 | **0,7235** |
| F1 (umbral 0,5) | 0,2823 | **0,2823** | 0,2748 | **0,2815** |
| **recall@FPR ≤ 1 %** | 0,0418 | **0,0418** | 0,0183 | **0,0418** |
| Filas de entrenamiento | 240 000 | 240 000 | 435 072 | 435 072 |

**La columna `scale_pos_weight` se reproduce cifra por cifra.** Es el control del experimento: esa
rama no pasa por `balance_smote`, luego la corrección no debía moverla, y no la mueve. Con ello
queda establecido que el banco es determinista con semilla 42 y que **cualquier diferencia en la
columna SMOTE es atribuible a la corrección y a nada más**.

**Lo que cambia es exactamente el punto de operación.** El `recall@FPR ≤ 1 %` de la rama SMOTE
pasa de 0,0183 a 0,0418: de detectar **95** de los 5 188 fraudes a detectar **217**, el mismo
número que `scale_pos_weight`. Los dos modelos coinciden ahí hasta el último decimal
(0,041827293754818…, que es exactamente 217/5 188; el contaminado daba 95/5 188). Dicho de otro modo: **la ventaja de 2,3× no existía**; era el coste de haber tuneado
la rama SMOTE contra una validación con interpolaciones dentro.

## 5. Configuración servida (8 features con codificación por frecuencia)

Esta configuración **no tiene equivalente en el documento anterior** —no se midió— y es la que
corresponde al modelo que hoy sirve la API, así que es la que debe sostener la decisión.

| Métrica | `scale_pos_weight` | SMOTE | Δ |
|---|---|---|---|
| AUPRC de validación (Optuna) | **0,4826** | 0,4607 | −0,0219 |
| AUPRC | **0,4984** | 0,4893 | −0,0091 |
| AUC-ROC | **0,8982** | 0,8926 | −0,0056 |
| F1 (umbral 0,5) | **0,4791** | 0,4783 | −0,0008 |
| Precisión / Recall (0,5) | 0,3298 / **0,8757** | **0,3334** / 0,8464 | |
| **recall@FPR ≤ 1 %** | **0,2134** | 0,1968 | **−0,0166** |
| Filas de entrenamiento | 240 000 | 435 072 | +81 % |
| `scale_pos_weight` aplicado | 9,68 | 1,00 | |

Aquí `scale_pos_weight` sí gana, pero por un margen **modesto y honesto**: 1,08 veces en el punto
de operación (0,2134 frente a 0,1968), no 2,3. Y lo consigue entrenando con un 45 % menos de filas
y sin sintetizar ejemplos.

El AUPRC de validación queda en el mismo orden que el de test en las dos ramas (0,4826 → 0,4984 y
0,4607 → 0,4893). Esa es la firma de una validación limpia; la firma de la fuga es un AUPRC de
validación disparado, y aquí valía exactamente 1,0000 (§6).

> **Aviso de trazabilidad.** El AUPRC de 0,4984 de esta tabla **no es** el valor oficial de D3 ni
> el del modelo servido. Sale de `export_model.py` (sin imputación ni escalado, 300 000 filas,
> 10 trials); el 0,4846 de `model_metrics.json` sale de `train.py` con el protocolo homogéneo del
> grupo de control, y el modelo servido se exporta con 1 000 000 de filas y 30 trials. Son tres
> corridas distintas y no deben mezclarse (ver F6 y F7).

## 6. Verificación: el camino defectuoso reproduce la tabla anterior

El diagnóstico no se afirma, se comprueba. Se reconstruyó la secuencia exacta que tenía `main()`
antes de la corrección —en un script aparte, sin reintroducir el defecto en el repositorio— y se
corrió con la misma semilla y los mismos 10 trials:

```python
x_tr, x_te, y_tr, y_te = temporal_split(x, y, test_size=0.2)
x_tr, y_tr = balance_smote(x_tr, y_tr)                       # <-- el defecto
best_params, best_val = tune_xgb(x_tr, y_tr, n_trials=10, scale_pos_weight=1.0)
model = train_xgb(x_tr, y_tr, **best_params)
```

| Rama SMOTE | AUPRC (val) | AUPRC | AUC-ROC | F1 | recall@FPR ≤ 1 % |
|---|---|---|---|---|---|
| base · camino defectuoso, hoy | **1,0000** | 0,19514 | 0,7223 | 0,2748 | 0,0183 |
| base · publicado el 15-ago | no se registró | 0,19514 | 0,7223 | 0,2748 | 0,0183 |
| base · corregido | 0,2034 | 0,19514 | 0,7235 | 0,2815 | **0,0418** |
| freq · camino defectuoso, hoy | **1,0000** | 0,4856 | 0,8878 | 0,4819 | 0,2076 |
| freq · corregido | 0,4607 | 0,4893 | 0,8926 | 0,4783 | 0,1968 |

Tres lecturas:

1. **El camino defectuoso reproduce la columna SMOTE del 2026-08-15 en las cuatro métricas
   publicadas.** El defecto diagnosticado es, en efecto, el que produjo aquellas cifras.
2. **El AUPRC de validación valía 1,0000 en las dos configuraciones** — la misma firma que
   `2026-08-15-fuga-lstm-y-optuna.md` §1 describe para la fuga equivalente de `train.py`. Un
   1,0000 de validación contra un 0,195 de test no es un modelo bueno: es una validación que no
   mide nada.
3. **El AUPRC de test no se entera.** Las tres filas base valen 0,19514 (difieren en el séptimo
   decimal) mientras el `recall@FPR ≤ 1 %` se mueve de 0,0183 a 0,0418. Es el mejor argumento
   disponible para el Capítulo III de por qué el indicador operativo declarado es el recall a FPR
   fija y no el AUPRC: la fuga es invisible en uno y evidente en el otro.

**Matiz que conviene declarar antes de que lo pregunten.** La fuga no degrada el test de forma
sistemática: en la configuración base hunde el punto de operación (0,0183 frente a 0,0418), pero
en la de frecuencia el modelo contaminado queda incluso algo por encima (0,2076 frente a 0,1968).
Lo que una validación fugada destruye no es necesariamente el desempeño, sino **la
justificación**: si el mejor valor de validación es 1,0000, la elección de hiperparámetros deja de
apoyarse en nada. El defecto se corrige aunque en un caso el número contaminado luzca mejor.

## 7. Decisión

**El modelo servido sigue usando `scale_pos_weight`** — la decisión 8 de `03-CORRECCIONES.md` se
mantiene—, pero **el peso de los dos argumentos se invierte**:

- **Estructural (ahora es el que decide):** SMOTE no admite faltantes, así que la rama SMOTE
  obliga a imputar el RTT, y un modelo entrenado sin `NaN` que en producción recibe `NaN` no tiene
  aprendida la dirección por defecto de cada corte. Es el sesgo entrenar↔servir que
  `2026-07-16-rtt-default-shap-finding.md` ya demostró capaz de **invertir el ranking**
  legítimo/sospechoso. Este argumento no depende de ninguna medición y sigue intacto.
- **Empírico (ahora es secundario):** en la configuración servida `scale_pos_weight` rinde 1,08
  veces más en el punto de operación; en la base, las dos ramas empatan. Es una preferencia
  razonable, no una diferencia de categoría.

**Lo que hay que corregir en el texto de la tesis:** cualquier frase que diga que
`scale_pos_weight` detecta «2,3 veces más fraude» que SMOTE. Ese número venía de la corrida
contaminada. La formulación correcta es que **las dos ramas rinden de forma equivalente y la
elección se justifica por compatibilidad con el contrato de la API**, no por desempeño.

## 8. Archivos tocados

`research/ml/export_model.py` (fuga corregida · `--seed` · `served` en MLflow ya no se declara
`True` en corridas con `--out`) · `research/ml/models/baseline_xgb.py` (la semilla llega al SMOTE
interno) · `research/tests/test_preprocess.py` (test de regresión, 13 pruebas) ·
`research/docs/experiments/2026-08-15-smote-vs-scale-pos-weight.md` (anotado como superado).
