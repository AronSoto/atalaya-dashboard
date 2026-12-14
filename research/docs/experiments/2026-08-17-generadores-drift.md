# Los dos generadores de drift y su techo de aprendizaje (D4)

**Fecha de medición:** 2026-08-17
**Dimensión:** D4 · Recuperación ante drift
**Corrección:** F11 de `research/docs/bitacora-correcciones-2026-08-17.md`
**Comando:**

```bash
python -m research.ml.adaptive.experiment --both --seeds 42,7,2026 --n-rows 30000
```

El generador de la regla posterior al drift **decide si el objetivo del 95 % es alcanzable**, así que se declaran los dos y se publica el techo de cada uno. `TR` es `Er − Ed` (eventos). El techo oracle sale de `rule_ceiling.py`: un modelo entrenado sobre datos puros del régimen posterior, con hasta el doble de muestras de las que ve la capa adaptativa. Si el oracle tampoco llega al objetivo, el límite es del generador y no del sistema.

---

## 1. Tabla comparativa

| Generador | Semilla | AUPRC pre-drift | Objetivo (95 %) | AUPRC máx. post-drift | Techo oracle | ¿Techo ≥ objetivo? | ¿Recuperó? | TR (eventos) |
|---|---|---|---|---|---|---|---|---|
| `independent` | 42 | 0,9211 | **0,8750** | 0,7582 | 0,8016 | NO | **no** | — |
| `independent` | 7 | 0,3817 | **0,3626** | 0,0602 | 0,6914 | sí | **no** | — |
| `independent` | 2026 | 0,7290 | **0,6925** | 0,7531 | 0,7657 | sí | sí | **8000** |
| `sign_flip` | 42 | 0,8958 | **0,8510** | 0,8880 | 0,9171 | sí | sí | **9000** |
| `sign_flip` | 7 | 0,3962 | **0,3764** | 0,5499 | 0,5685 | sí | sí | **8000** |
| `sign_flip` | 2026 | 0,7134 | **0,6778** | 0,6933 | 0,7238 | sí | sí | **9000** |

## 2. Cómo se lee

Las dos últimas columnas responden preguntas distintas y no hay que confundirlas: **¿Techo ≥ objetivo?** dice si el objetivo era alcanzable *para cualquier modelo*, y **¿Recuperó?** dice si la capa adaptativa llegó. Cruzándolas salen cuatro casos:

| Techo ≥ objetivo | Recuperó | Lectura |
|---|---|---|
| sí | sí | El sistema hace su trabajo: hay `TR` y significa lo que dice |
| **NO** | no | **El listón era imposible por construcción del generador**, no un fallo del sistema |
| sí | **no** | **Límite real de la capa adaptativa**: el objetivo era alcanzable y no llegó |
| NO | sí | El oracle subestima el techo (se entrena sobre datos puros de un solo régimen) |

Por eso el experimento oficial usa `sign_flip`, que **equipara la dificultad** de los dos regímenes: no se bajó el umbral del 95 %, se corrigió un generador mal calibrado. El histórico `independent` se publica aquí al lado, con su techo, para que la decisión sea verificable y no una afirmación.

### Casos que NO se pueden atribuir al generador

Estas filas tenían el objetivo al alcance de un modelo con información perfecta y la capa adaptativa aun así no recuperó. Son limitaciones del sistema y se discuten como tales en el Capítulo V, sin escudarse en el generador:

- `independent` semilla 7 (techo 0,6914 ≥ objetivo 0,3626, pero el máximo post-drift se queda en 0,0602)

El patrón que comparten es un régimen previo ya difícil (AUPRC pre-drift bajo), donde un único reentrenamiento sobre la ventana reciente no basta para volver al 95 %.

## 3. Reproducir

```bash
python -m research.ml.adaptive.experiment --both --seeds 42,7,2026 --n-rows 30000
# el techo por separado, si se quiere auditar solo esa mitad:
python -m research.ml.adaptive.rule_ceiling --rule-shift independent
python -m research.ml.adaptive.rule_ceiling --rule-shift sign_flip
```
