# D4 · Por qué el sistema no recuperaba al 95 %, y qué palanca sí funciona

**Fecha de medición:** 2026-08-15
**Semillas:** 42, 7, 2026
**Depende de:** `2026-08-15-tr-umbral-95.md` (corrección del umbral).

Este documento consolida tres mediciones:

| Evidencia | Archivo | Comando |
|---|---|---|
| Barrido de palancas, generador histórico | `2026-08-15-recuperacion-95.md` + `recovery_sweep_raw.csv` | `python -m research.ml.adaptive.recovery_sweep` |
| Barrido de palancas, generador equiparado | `2026-08-15-recuperacion-95-sign_flip.md` + `recovery_sweep-sign_flip_raw.csv` | `python -m research.ml.adaptive.recovery_sweep --rule-shift sign_flip` |
| Techo de aprendizaje por régimen | este documento, §2 | `python -m research.ml.adaptive.rule_ceiling` |

---

## 1. Las cuatro palancas, medidas una a una

Con el generador histórico (`--rule-shift independent`, dos reglas sorteadas de forma
independiente), ninguna configuración alcanza el criterio de aceptación de 3/3 semillas:

| Palanca | Configuración | Semillas con TR finito | Veredicto |
|---|---|---|---|
| — | baseline (ventana 6000) | 1/3 | punto de partida |
| 1 · acumulativo | solo datos post-drift | 1/3 | **indiferente** (con un reentreno equivale al baseline) |
| 1 · acumulativo | histórico completo + post-drift | 0/3 | **empeora mucho** (AUPRC 0,27–0,29) |
| 2 · ventana | 2000 | **2/3** | **la mejor del grupo** |
| 2 · ventana | 5000 / 10000 | 1/3 | sin mejora |
| 3 · varios reentrenos | 4 ciclos, ventana 2000 | 1/3 | mejora la semilla 7, empeora la 2026 |
| 4 · ponderación | post-drift ×5 / ×20 | 0/3 y 1/3 | **empeora** |

**Hallazgo principal de esta tabla:** la palanca 1 en su versión «histórico completo» y la
palanca 4 son *contraproducentes*, y por la misma razón. Bajo *real concept drift* la regla
`P(y|X)` se reescribe: los ejemplos previos al drift no son datos escasos, son datos con la
etiqueta contraria. Mezclarlos con los nuevos —o darles cualquier peso— le enseña al retador
dos reglas incompatibles a la vez. Reducir la ventana (palanca 2) funciona por el mismo
motivo invertido: reentrena antes y con datos exclusivamente del régimen nuevo.

Esto contradice el diagnóstico de partida («el retador aprende de pocos ejemplos y se
estanca»): el problema no era la cantidad de datos.

## 2. El techo real: el criterio era inalcanzable por construcción

`TR` es un indicador **relativo** — exige volver al 95 % del AUPRC previo al drift. El
generador histórico sortea la regla A y la regla B de forma independiente, así que sus
dificultades intrínsecas no tienen por qué parecerse. Para separar «el sistema no se adapta»
de «la regla nueva es más difícil», se entrenó un modelo **oracle** sobre datos puros del
régimen post-drift, con hasta el doble de muestras de las que ve la capa adaptativa:

```bash
python -m research.ml.adaptive.rule_ceiling
```

| Semilla | AUPRC pre | Objetivo 95 % | Oracle máx. (12 000 muestras puras) | ¿Alcanzable? |
|---|---|---|---|---|
| 42 | 0,9211 | 0,8750 | 0,8016 | **NO** |
| 7 | 0,3795 | 0,3605 | 0,6914 | sí |
| 2026 | 0,7290 | 0,6925 | 0,7548 | sí |

En la semilla 42 **ni un modelo con información perfecta del régimen nuevo alcanza el
objetivo**. Ninguna palanca de reentrenamiento podía lograrlo: el límite es del generador de
drift, no del sistema adaptativo. Y en la semilla 7 ocurre lo contrario — la regla A resultó
tan difícil (AUPRC 0,38) que el objetivo queda por debajo del desempeño post-drift, de modo
que «recuperar» sale casi gratis.

Dicho de otro modo: con dos reglas sorteadas aparte, **el TR mide tanto la suerte del sorteo
como la capacidad de adaptación**, que es justo lo que la dimensión D4 dice medir.

## 3. Generador de dificultad equiparada (`sign_flip`)

Se añadió una segunda forma de construir la regla post-drift, seleccionable con
`--rule-shift sign_flip`: **w_b = w_a con el signo invertido en un subconjunto aleatorio de
features**. La regla cambia de verdad —un modelo entrenado con A se equivoca sistemáticamente
con B— pero cada feature conserva su magnitud de influencia, de modo que ambos regímenes son
igual de aprendibles. El umbral del 95 % **no se toca**; lo que se corrige es el instrumento.

Verificación con el mismo diagnóstico oracle (`--rule-shift sign_flip`): las tres semillas
pasan a ser alcanzables, y en la 42 el oracle llega a 0,9171 frente a un objetivo de 0,8510.

Resultado del barrido completo bajo este generador:

| Configuración | Semillas con TR finito | TR por semilla (42 · 7 · 2026) |
|---|---|---|
| baseline (ventana 6000) | 2/3 | 9000 · 9000 · no |
| **ventana 2000** | **3/3** | 9000 · 5000 · 12000 |
| **ventana 5000** | **3/3** | 9000 · 8000 · 9000 |
| **ventana 10000** | **3/3** | 11000 · 13000 · 12000 |
| histórico completo | 1/3 | — |
| ponderado ×5 / ×20 | 1/3 | — |

**El criterio de aceptación de T2 se cumple con la palanca 2.** La configuración más estable
es `retrain_window = 5000`: TR = 9000 · 8000 · 9000 eventos (media 8 667, desviación 577).
`retrain_window = 2000` da el TR mínimo en una semilla (5000) pero con más dispersión.

## 4. Conclusión

1. De las cuatro palancas del plan, **solo la 2 (tamaño de ventana) mejora el TR**. Las
   palancas 1-histórico y 4 lo empeoran, y por una razón metodológica clara que vale la pena
   discutir en el Capítulo V: bajo *real concept drift* el histórico es ruido con la etiqueta
   invertida.
2. Con el generador histórico el objetivo del 95 % **es inalcanzable en la semilla 42 incluso
   para un oracle**, así que el «no recupera» de `2026-08-15-tr-umbral-95.md` no es un fallo
   del sistema adaptativo sino un artefacto del diseño del experimento.
3. Con un generador de dificultad equiparada, el sistema **sí recupera en las tres semillas**,
   con TR ≈ 8 700 eventos.

## 5. Decisión adoptada (2026-08-15): se reportan ambos

- **Medición principal de D4:** generador equiparado `sign_flip` con `retrain_window = 5000`.
  Pasa a ser el valor por defecto de `run_experiment()` y es lo que sirve
  `backend/app/data/drift_timeline.json` y muestra la consola.
- **Hallazgo metodológico:** el generador `independent` se conserva accesible con
  `--rule-shift independent` y se reporta en el Capítulo V como límite del indicador
  relativo — un TR medido contra el desempeño previo conflacta la capacidad de adaptación
  con la dificultad de la regla nueva.

Artefacto oficial regenerado con `--seed 42`:

| Magnitud | Valor |
|---|---|
| `pre_drift_auprc` | 0,8958 |
| AUPRC objetivo (95 %) | 0,8510 |
| `post_drift_static_auprc` | 0,2482 |
| `post_retrain_adaptive_auprc` | 0,7674 |
| `max_post_drift_auprc` | 0,8880 |
| `detections` | `[16000]` → **Tdet = 1000 eventos** |
| `retrains` | `[21000]` |
| **`tr_events`** | **9000 eventos** |

El estático cae de 0,8958 a 0,2482 (−72 %) y no se recupera; el adaptativo detecta el cambio
a los 1000 eventos, reentrena y vuelve al nivel objetivo a los 9000. **HE2 queda respaldada.**

## 6. Reproducción

```bash
# medición oficial de D4
python -m research.ml.adaptive.experiment --seed 42 --out backend/app/data/drift_timeline.json
python -m research.ml.adaptive.recovery_sweep --seeds 42,7,2026 --rule-shift sign_flip
python -m research.ml.adaptive.rule_ceiling --rule-shift sign_flip

# hallazgo metodológico (generador histórico)
python -m research.ml.adaptive.recovery_sweep --seeds 42,7,2026 --rule-shift independent
python -m research.ml.adaptive.rule_ceiling --rule-shift independent
```
