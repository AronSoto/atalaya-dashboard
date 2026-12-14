# Tratamiento del desbalance en el modelo servido: SMOTE o `scale_pos_weight`

**Fecha de medición:** 2026-08-15
**Dimensión:** D3 · Desempeño predictivo (preparación de datos)

> **La columna SMOTE de §2 está SUPERADA (2026-08-17, corrección F1).** Sus hiperparámetros se
> eligieron contra una validación contaminada: `export_model.py` sintetizaba con SMOTE **antes**
> de llamar a `tune_xgb`, así que el holdout interno de Optuna contenía interpolaciones del
> sub-train. **No citar esas cifras**, ni el «2,3 veces más» de §3, que se apoya en ellas.
> La columna `scale_pos_weight` **sigue siendo válida**: esa rama nunca llamó a `balance_smote`,
> y la re-corrida del 2026-08-17 la reprodujo cifra por cifra.
> Medición válida: [`2026-08-17-smote-vs-scale-pos-weight-v2.md`](2026-08-17-smote-vs-scale-pos-weight-v2.md).
> §1 (argumento estructural), §4 y §5 no dependen de la medición y siguen vigentes.

El documento declara «SMOTE solo en train». `research/ml/export_model.py` —el que produce el
modelo que la API sirve— nunca aplicó SMOTE: compensa el desbalance con `scale_pos_weight` de
XGBoost. Código y documento decían cosas distintas, y el jurado lo pregunta.

---

## 1. Por qué el modelo servido no puede usar SMOTE

No es una preferencia, es una incompatibilidad:

1. **La API envía `NaN` cuando falta el RTT.** No es un descuido: fabricar un valor por defecto
   (`RTT_DEFAULT = 100`) dominaba el score vía SHAP e **invertía el ranking** legítimo/sospechoso
   —0,10 frente a 0,09, con NaN 0,07 frente a 0,62— (`2026-07-16-rtt-default-shap-finding.md`).
   XGBoost trata el faltante de forma nativa aprendiendo una dirección por defecto en cada corte.
2. **SMOTE no admite faltantes.** Verificado: `SMOTE().fit_resample()` sobre una matriz con NaN
   lanza `ValueError: Input X contains NaN`. Interpola entre vecinos, y no hay distancia
   euclídea con un NaN de por medio.
3. Por tanto, aplicar SMOTE al modelo servido **obliga a imputar el RTT**, y un modelo entrenado
   sin NaN que en producción recibe NaN no tiene aprendida la dirección por defecto: es el
   mismo sesgo entrenar↔servir que ya demostró romper el ranking.

## 2. Medición de las dos ramas

```bash
python -m research.ml.export_model --csv research/data/raw/rba/rba-dataset.csv \
  --target is_attack_ip --nrows 300000 --trials 10 --balance scale_pos_weight
python -m research.ml.export_model ... --balance smote
```

Misma partición temporal 80/20, mismos 10 trials de Optuna, mismo test de 60 000 eventos.
Configuración reducida frente a la de producción (1 000 000 filas, 30 trials) para acotar el
coste: sirve para comparar las dos ramas entre sí, no como valor oficial del modelo servido.

> **Dos avisos sobre esta tabla.** (1) La columna SMOTE está superada (ver la nota de arriba).
> (2) El comando ya no la reproduce tal cual: se midió con las 6 features base, y la
> codificación por frecuencia —que entró en `export_model.py` en el mismo commit `cd5b504`— es
> hoy el comportamiento por defecto. Para reproducirla hay que añadir `--no-freq-encoding`.

| Métrica | `scale_pos_weight` | SMOTE | Δ |
|---|---|---|---|
| AUPRC | 0,19498 | 0,19514 | +0,0002 |
| AUC-ROC | **0,7237** | 0,7223 | −0,0014 |
| F1 (umbral 0,5) | **0,2823** | 0,2748 | −0,0075 |
| **recall@FPR ≤ 1 %** | **0,0418** | 0,0183 | **−0,0235** |
| Filas de entrenamiento | 240 000 | 435 072 | +81 % |
| `scale_pos_weight` aplicado | 9,68 | 1,00 | |

## 3. Decisión

**El modelo servido usa `scale_pos_weight`.** Lo sostienen dos argumentos independientes:

- **Estructural:** SMOTE exige imputar el RTT y reintroduce un sesgo entrenar↔servir ya
  demostrado dañino en este mismo sistema.
- **Empírico:** el AUPRC es indistinguible (Δ = 0,0002, ruido), pero en el **punto de operación
  real** —el fraude detectado sin pasar del 1 % de falsos positivos— `scale_pos_weight` rinde
  **2,3 veces más** (0,0418 frente a 0,0183). Y lo consigue entrenando con un 45 % menos de
  filas, sin sintetizar ejemplos.

Que el AUPRC empate y el recall a FPR fija no lo haga es coherente: SMOTE reequilibra la clase
minoritaria y desplaza la probabilidad hacia arriba de forma uniforme, lo que apenas altera la
**ordenación** global (AUPRC) pero degrada la **cabeza del ranking**, que es justo donde opera
un sistema con umbral alto.

**Los tres baselines del grupo de control (D3) sí usan SMOTE**, porque ahí la pregunta es otra:
comparar familias de modelos bajo un protocolo idéntico, con los datos escalados e imputados.
No es una incoherencia sino dos preguntas distintas, y el Capítulo III debe decirlo así:

> El tratamiento del desbalance depende del rol del modelo. En la comparación de línea base se
> aplica SMOTE solo al conjunto de entrenamiento, según el protocolo declarado. En el modelo
> desplegado se emplea `scale_pos_weight`, porque el servicio de inferencia entrega el
> tiempo de ida y vuelta como valor faltante cuando la medición no está disponible, y el
> sobremuestreo sintético no admite faltantes.

## 4. Corrección al Anexo 2 del documento

La fila «Balanceo de la clase minoritaria → `preprocess.py :: balance_smote()`» debe precisar
que aplica a los modelos base. Añadir una fila para el modelo servido:

| Concepto | Expresión | Uso | Módulo | Biblioteca |
|---|---|---|---|---|
| Ponderación de la clase minoritaria | `scale_pos_weight = n_neg / n_pos` | Modelo servido en producción | `research/ml/export_model.py` | xgboost |

## 5. Archivos tocados

`research/ml/export_model.py` (`--balance`, `--out`) ·
`research/ml/models/baseline_xgb.py` (`tune_xgb(scale_pos_weight=...)`)
