# Codificación por frecuencia: la promesa del Capítulo III, medida (D3)

**Fecha de medición:** 2026-08-15
**Dimensión:** D3 · Desempeño predictivo
**Depende de:** `2026-08-15-fuga-lstm-y-optuna.md` (el protocolo sin fuga es la línea base)

El documento promete «one-hot en baja cardinalidad y **frecuencia** en alta (país, dispositivo,
navegador)», y el Anexo 2 marca `research/ml/data/features.py` con asterisco. No estaba
implementada: la matriz tenía seis features y `browser`, `os` y `asn` no entraban.

---

## 1. Qué se implementó

`freq(c) = n_c / N` por columna, **ajustada solo con el tramo de train** (`frequency_maps()`
sobre `feats.iloc[:cut]`, con el mismo corte temporal 80/20 que usa `temporal_split`). Las
categorías que no aparecen en train reciben `0.0`, que es la frecuencia mínima posible y por
tanto la lectura correcta de «jamás vista». El faltante es su propia categoría (`<missing>`),
con su frecuencia real, no un «no visto».

No es *target encoding*: la frecuencia se calcula sobre la distribución de la feature, nunca
sobre la etiqueta.

Columnas y cardinalidad observada en train (240 000 eventos):

| Columna | Categorías |
|---|---|
| `country` | 175 |
| `device_type` | 6 |
| `browser` | 784 |
| `os` | 212 |
| `asn` | 2 424 |

## 2. Resultado

```bash
python -m research.ml.train --models xgb,ae,lstm \
  --csv research/data/raw/rba/rba-dataset.csv --target is_attack_ip --nrows 300000 \
  --freq-encoding
```

| Modelo | AUPRC sin freq | AUPRC con freq | Δ | recall@FPR≤1 % sin → con |
|---|---|---|---|---|
| **XGBoost** | 0,1943 | **0,4868** | **+0,2925** | 0,0183 → **0,1991** |
| **LSTM** | 0,2196 | **0,2533** | +0,0337 | 0,0509 → 0,0428 |
| **Autoencoder** | 0,0913 | 0,0903 | −0,0010 | 0,0023 → 0,0021 |

El AUC-ROC de XGBoost sube de 0,7246 a 0,8957. En términos operativos, el indicador que
importa —fraude detectado sin pasar del 1 % de falsos positivos— pasa de 0,0183 a 0,1991:
**casi once veces más fraude atrapado al mismo coste de fricción**.

El Autoencoder no se mueve, y es esperable: se entrena solo con la clase legítima y puntúa por
error de reconstrucción, así que añadir features informativas para la clase minoritaria no le
aporta. El LSTM mejora poco: ya extraía señal equivalente de la secuencia por usuario.

**La codificación por frecuencia devuelve el liderazgo a XGBoost** (0,4868 frente a 0,2533 del
LSTM), lo que resuelve la inversión de ranking documentada en `2026-08-15-fuga-lstm-y-optuna.md`
y respalda que el modelo servido siga siendo el tabular.

## 3. Control: ¿la ganancia es del ASN?

El objetivo supervisado es `is_attack_ip`, que es una **propiedad de la IP**; el ASN es la red
que posee esa IP. Cabía sospechar que el modelo estuviera aprendiendo «esta red es rara» ≈
«esta IP está en la lista de atacantes», es decir, un **proxy de la etiqueta** más que una señal
de comportamiento. Se aisló con dos corridas de XGBoost:

```bash
python -m research.ml.train --models xgb --trials 10 --freq-encoding --freq-cols asn
python -m research.ml.train --models xgb --trials 10 --freq-encoding \
    --freq-cols country,device_type,browser,os
```

| Configuración | AUPRC | AUC-ROC | recall@FPR≤1 % |
|---|---|---|---|
| Base, 6 features, sin frecuencia | 0,1943 | 0,7246 | 0,0183 |
| Solo `asn_freq` | 0,4636 | 0,8899 | 0,1901 |
| Sin ASN (`country`, `device_type`, `browser`, `os`) | **0,3882** | 0,8610 | 0,1205 |
| Las cinco columnas | 0,4868 | 0,8957 | 0,1991 |

> Las dos corridas de aislamiento usan `--trials 10` frente a los 30 de las corridas
> completas, para acotar el coste. Sirven para comparar entre sí y contra la base, no para
> sustituir los valores oficiales.

**Conclusión del control: la ganancia no es un artefacto del ASN.** Sin ASN, las otras cuatro
columnas por sí solas llevan el AUPRC de 0,1943 a 0,3882, es decir, lo duplican. Las dos
familias aportan señal en buena medida **redundante** (0,2693 + 0,1939 de mejora por separado
frente a 0,2925 juntas): ambas son proxies de «huella de cliente inusual», y ninguna es
responsable exclusiva del salto.

Aun así, la advertencia se mantiene y debe quedar escrita en el Capítulo III: con
`is_attack_ip` como objetivo sustituto, cualquier feature derivada de la IP comparte origen con
la etiqueta. No es fuga —ninguna información del test ni de la etiqueta entra en la feature—
pero sí una **limitación del target sustituto**, que la tesis ya justifica usar porque el ATO
confirmado es de 11 casos en 1 000 000.

## 4. Brecha entre el benchmark y el modelo servido

`LoginEvent` (contrato de `POST /score`) declara `ip_country` e **`ip_asn`** —este último
presente pero **sin usar** en `event_to_features`—. No declara `device_type`, `browser` ni `os`.

| Feature | ¿Servible hoy? |
|---|---|
| `country_freq` | sí, desde `ip_country` |
| `asn_freq` | sí, desde `ip_asn` (el campo existe, falta cablearlo) |
| `device_type_freq`, `browser_freq`, `os_freq` | **no**: no están en el contrato de la API |

Es decir, el benchmark offline mediría con features que el modelo desplegado no puede ver, y
servir el modelo con frecuencia exige además **versionar los mapas de frecuencia junto al
artefacto** (hoy `scorer.joblib` solo guarda `{model, feature_cols, version}`).

### Decisión adoptada (2026-08-15): recortar el benchmark a lo servible

Se descartó reportar una cifra que el sistema desplegado no puede alcanzar. La tesis mide **un
sistema desplegable**, así que el benchmark oficial de D3 y el modelo servido usan el mismo
vector: las 6 features base más `country_freq` y `asn_freq` (`SERVED_FREQ_COLS`).

Cambios que exigió la decisión:

1. `backend/app/services/features.py`: `event_to_features(event, freq_maps)` reconstruye
   `country_freq` desde `ip_country` y `asn_freq` desde `ip_asn` —campo que ya existía en
   `LoginEvent` y estaba **sin cablear**—. Una categoría no vista vale 0,0; el ausente usa la
   categoría `<missing>` si el train la registró.
2. El artefacto `scorer.joblib` pasa a guardar `freq_maps` junto a `{model, feature_cols,
   version}`. Se serializan como diccionarios planos, no como `pd.Series`: la imagen de la API
   no tiene pandas y cargar el artefacto no debe añadir esa dependencia.
3. `Scorer` (Protocol) expone `feature_cols` y `freq_maps`, y `retrainer.py` los toma del
   **campeón** en vez de la constante `FEATURE_ORDER`. Sin esto, un retador entrenado sobre 6
   features se compararía por AUC contra un campeón de 8 y la promoción no significaría nada.
4. `export_model.py` ajusta los mapas sobre el 80 % de train y los guarda en el artefacto.

`device_type_freq`, `browser_freq` y `os_freq` quedan **fuera** y su medición (AUPRC 0,4868 con
las cinco columnas) se reporta solo como cota superior de lo que daría ampliar el contrato de
la API. El Capítulo III debe decir que la codificación por frecuencia se aplica a país y ASN,
y por qué las otras tres quedan fuera del alcance del prototipo.

## 5. Archivos tocados

`research/ml/data/features.py` (`FREQ_COLS`, `SERVED_FREQ_COLS`, `frequency_maps`,
`add_frequency_features`, `maps_to_dict`, `matrix_columns`, `frame_to_matrix`) ·
`research/ml/train.py` (`--freq-encoding`, `--freq-cols`) · `research/ml/export_model.py`
(`--no-freq-encoding`, `--balance`, `--out`) · `backend/app/services/features.py` ·
`backend/app/services/scoring_service.py` · `backend/app/adaptive/retrainer.py` ·
`research/tests/test_preprocess.py` · `backend/tests/test_features.py`
