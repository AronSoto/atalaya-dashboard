# Bitácora de ejecución — 2026-08-15

> **Extraída de `.claude/02-EJECUCION.md` §10 (corrección F3).** Ese directorio está en
> `.gitignore`, así que las cifras oficiales, los ocho hallazgos y las tres decisiones vivían
> fuera del control de versiones siendo material directo de los Capítulos IV y V.
>
> La numeración §10.x se conserva **idéntica** para que las citas existentes sigan resolviendo.
>
> **Fecha de la ejecución:** 2026-08-15 · **Extraída el:** 2026-08-17

---

## 10. Ejecución — qué se hizo (2026-08-15)

> Sección añadida al cerrar el plan. **Las 22 tareas están cerradas.** T6 y T10 quedaron con
> reservas el 15-ago y se cerraron el 17-ago (F5 y el Capítulo III); T21 se cerró con F4 (ver el estado real en §10.1 y los pendientes en §10.5). Aquí queda el resultado
> de cada una, los hallazgos que el plan no anticipaba y lo que sigue pendiente, para que quien
> retome el trabajo —o Claude Cowork mientras se redacta la tesis— no tenga que reconstruirlo.

### 10.1 Estado por tarea

**Historia de esta tabla.** La versión del 15-ago marcaba las 22 tareas con ✅ mientras la §10.5
del mismo documento reconocía pendientes, y T10 no aparecía. F14 (17-ago) puso el estado real:
T6 y T21 con reservas, T10 abierta. **F5, F4 y el Capítulo III las cerraron ese mismo día**, así
que hoy las 22 están en ✅ — pero cada fila conserva cuál era su reserva y cómo se cerró, que es
lo que el Capítulo IV necesita poder contar.

| Tarea | Estado | Resultado |
|---|---|---|
| T1 · umbral 80 % → 95 % | ✅ | `recovery_threshold` parametrizado; `recovery_time_events` → `tr_events`. Con el criterio declarado, la configuración original **no recuperaba** |
| T2 · alcanzar el 95 % | ✅ | Las 4 palancas medidas sobre 3 semillas. Solo la ventana de reentreno mejora; el histórico y la ponderación **empeoran**. **TR = 9 000 eventos** |
| T3 · instrumento ISA | ✅ | Modelo `SurveyResponse`, `/dashboard/survey` con los 19 ítems literales, `/api/survey` (POST · GET · CSV), 15 tests |
| T4 · drift_suite | ✅ | 6 escenarios × 3 semillas. **TDD = 76,7 %** (23/30) · **Tdet = 1 023 ± 886 eventos** |
| T5 · TPM y Tad | ✅ | `retrain_history.jsonl` persistente, contadores reconstruidos al arrancar, panel en la consola |
| T6 · MLflow runtime | ✅ | Experimento `runtime-retraining` con métricas y artefacto por ciclo. **Las 4 reservas quedaron cerradas con F5 (2026-08-17):** existen `mlflow-runtime.png` y `mlflow-runtime-promocion.png` versionadas; el experimento está en el file store y entra en `mlruns_summary.csv`; los 2 runs son no degenerados (0,5462/0,5109 y 0,4789/0,9989 sobre 1 362 y 3 362 eventos); el conteo coincide con `/adaptive/status` (`n_retrains_triggered = 2`, `n_promotions = 1`). → `2026-08-17-loop-runtime-promocion-rechazo.md` |
| T7 · fuga LSTM | ✅ | **Tres** fugas corregidas (ver §10.2). El ranking del grupo de control se invirtió |
| T8 · SMOTE vs `scale_pos_weight` | ✅ | Decidido `scale_pos_weight`. **Corregido el 2026-08-17 (F1):** el «2,3× mejor en `recall@FPR≤1 %`» era artefacto de una fuga SMOTE→Optuna en `export_model.py`. Sin la fuga, las dos ramas **empatan** en configuración base (0,0418 ambas) y `scale_pos_weight` gana 1,08× en la servida. La decisión se mantiene, sostenida por el argumento estructural (SMOTE obliga a imputar el RTT). → `2026-08-17-smote-vs-scale-pos-weight-v2.md` |
| T9 · codificación por frecuencia | ✅ | AUPRC 0,1943 → **0,4846**. Recortada a lo servible (`country`, `asn`) y cableada de punta a punta |
| T10 · asimetría sintético/real | ✅ | Cierre **documental**: la justificación de medir D1 y D4 sobre flujo sintético con drift inducido y D3 sobre el corpus real quedó redactada en el **Capítulo III, apartado 3.1.5**. El fundamento técnico está en `trazabilidad-dimensiones.md` («Nota sobre D1 y D4») |
| T11 · prueba de carga | ✅ | **LP95 72 ms** hasta 25 usuarios · **120 ms** con tráfico mixto · **TH 127,3 req/s**. HE3 **no** se cumple de forma incondicional |
| T12 · curvas PR/ROC | ✅ | `curves()` + schema + `model-curves.tsx`; 200 puntos por curva y matriz de confusión |
| T13 · diagramas | ✅ | 8 diagramas en `research/docs/architecture/`, cada uno en `.mmd` + `.svg` + `.png` |
| T14 · coherencia SHAP | ✅ | **100,00 %** sobre 2 000 eventos de test (Δ máx. 3,87e-07) |
| T15 · trazabilidad | ✅ | `research/docs/trazabilidad-dimensiones.md` |
| T16 · KPIs reales | ✅ | Cero literales: agregados de Postgres + P95 medido en vivo del header `X-Response-Time` |
| T17 · AUTH_REQUIRED | ✅ | `true` por defecto; el cliente envía `Bearer` y maneja el 401 |
| T18 · umbrales duplicados | ✅ | `decisionFromScore` los toma de `/health.thresholds` vía `useThresholds()` |
| T19 · hash de `user_id` | ✅ | SHA-256 truncado con sal de entorno (`USER_ID_SALT`) |
| T20 · cobertura y CI | ✅ | Vitest en el frontend + `research/tests` + CI con 3 jobs y `typecheck`. Conteo al cierre (2026-08-15): 25 Vitest · 12 research · 44 backend. **Al 2026-08-17: 26 · 43 · 44 = 113** (F15; el comando que lo produce está en el `README.md` de la raíz) |
| T21 · higiene MLflow | ✅ | Run basura eliminado y `mlruns_portable.py` escrito. La reserva del 15-ago —era un no-op en Windows, porque reapuntaba a la ruta de la máquina actual— **se cerró con F4 (2026-08-17)**: ahora escribe rutas **relativas**, se ejecutó de verdad sobre los 64 `meta.yaml`, `--check` sale limpio y `mlflow ui --backend-store-uri ./mlruns` lista los 3 experimentos **resolviendo los artefactos** |
| T22 · documentación | ✅ | Título 2026, veto al estudio de usuarios retirado, referencias muertas corregidas |

### 10.2 Hallazgos que el plan no anticipaba

Esto es lo más valioso para los Capítulos IV y V, porque son defectos reales encontrados al
medir, no al leer el código.

1. **Había tres fugas de datos, no una.** Además de la del LSTM: (a) la imputación de la
   mediana en `build_feature_matrix` filtraba para **los tres** modelos; (b) **SMOTE se
   aplicaba antes de que Optuna separase su holdout**, de modo que la validación contenía
   interpolaciones sintéticas de su propio train — el `AUPRC(val) = 1.0000` era la firma. Los
   hiperparámetros del modelo servido se llevaban eligiendo contra una señal sin significado.
   → `2026-08-15-fuga-lstm-y-optuna.md`
2. **El ranking del grupo de control se invierte al homogeneizar el protocolo.** Con el mismo
   corte temporal y el mismo balanceo, LSTM (0,2196) superaba a XGBoost (0,1943). Al añadir la
   codificación por frecuencia que el Capítulo III promete, XGBoost vuelve a liderar (0,4846
   frente a 0,2542). Hay que justificar por qué se sirve XGBoost, y la razón es **operativa**
   (TreeSHAP exacto, `/score` puntúa un evento aislado, latencia), no predictiva.
3. **El criterio del 95 % era inalcanzable por construcción.** Con reglas pre y post drift
   sorteadas de forma independiente, ni un modelo *oracle* con datos perfectos del régimen
   nuevo alcanza el objetivo en la semilla 42. Se añadió un generador de dificultad equiparada
   (`--rule-shift sign_flip`); **el umbral del 95 % no se tocó**.
   → `2026-08-15-d4-analisis-recuperacion.md`
4. **HE3 no se cumple de forma incondicional.** Y el «P95 = 19 ms, 346,7 req/s» del informe
   anterior **no debe seguir citándose**: se midió sin enviar `rtt_ms` y no es reproducible. La
   latencia pura de inferencia es de 1,32 ms; el límite es de despliegue, no de modelo.
   → `2026-08-15-carga-lp95-th.md`
5. **Dos defectos de rendimiento que solo aparecen bajo carga:** el artefacto servía con
   `n_jobs=-1` heredado del entrenamiento (cada predicción de una fila peleaba por los 12
   núcleos: −32 % de latencia al fijarlo en 1), y `FeedbackStore.count()` era O(n) por append.
6. **El ASN se habría perdido en silencio.** El RBA guarda el ASN sin prefijo (`29695`); un
   cliente que enviara `AS29695` no habría encontrado la clave y `asn_freq` habría valido 0,0
   en cada petición, sin error. Se normaliza y hay un test que lo fija.
7. **`*.csv` en `.gitignore` ocultaba la evidencia** de los experimentos. Corregido con una
   excepción para `research/docs/experiments/`.
8. **El servicio MLflow ya existía** en `docker-compose.yml` (T6 pedía añadirlo); lo que
   faltaba era el cliente (`mlflow-skinny`) y la variable. Además, MLflow 3 dejaba las corridas
   en `RUNNING` para siempre en consolas Windows por un banner con emojis.

### 10.3 Decisiones tomadas (con Aron, no por defecto)

| Decisión | Elegido | Por qué |
|---|---|---|
| Medición oficial de D4 | **Reportar ambos** generadores | `sign_flip` como medición principal (TR = 9 000); el independiente como hallazgo metodológico sobre los límites de un indicador relativo |
| Benchmark vs. modelo servido (T9) | **Recortar a lo servible** | La tesis mide un *sistema desplegable*: benchmark y producción usan el mismo vector (6 base + `country_freq` + `asn_freq`). Coste: regenerar artefacto, `users_dataset` y resembrar Postgres |
| Balanceo del modelo servido | **`scale_pos_weight`** | SMOTE exige imputar el RTT y reintroduce el sesgo entrenar↔servir. ~~Además rinde 2,3× menos en el punto de operación~~ — **retirado el 2026-08-17 (F1):** ese 2,3× salía de una validación contaminada; medido sin la fuga el margen es 1,08× en la configuración servida y nulo en la base. El argumento estructural es el que decide |

### 10.4 Cifras oficiales tras la ejecución

| Dim | Indicador | Valor |
|---|---|---|
| D1 | TDD · Tdet | 76,7 % · 1 023 ± 886 eventos |
| D2 | TPM · Tad | expuestos en `/adaptive/status`; Tad ≈ 0,28 s |
| D3 | AUPRC / AUC / recall@FPR1 % | XGBoost **0,4846** / 0,8906 / 0,2093 · LSTM 0,2542 / 0,8174 / 0,0403 · AE 0,0902 / 0,5237 / 0,0027 |
| D4 | TR | **9 000 eventos** (umbral 95 %) |
| D5 | LP95 · TH | 72 ms (25 usuarios, scoring) · 120 ms (mixto) · 127,3 req/s |
| D6 | SHAP coherente · ISA | **100,00 %** · **sin medir** |

**Modelo servido:** `xgboost-is_attack_ip-scale_pos_weight-freq-1.1.0` — AUPRC 0,4511 sobre
1 000 000 de logins (antes 0,1973).

**Verde (2026-08-15):** `pytest` 44/44 · `research/tests` 12 · Vitest 25 · `ruff` · `mypy` ·
`pnpm typecheck` · `pnpm lint` · `pnpm build`.

**Verde (2026-08-17, tras F1–F15):** 44 backend · **43** `research/tests` · **26** Vitest = **113**.
El conteo se obtiene con el comando del `README.md` de la raíz (F15), no se transcribe a mano.

### 10.5 Lo que queda pendiente

1. **Aplicar el cuestionario del Anexo 2 al staff.** Es el único indicador de la matriz sin
   dato: sin respuestas no hay ISA ni alfa de Cronbach. El instrumento está construido y
   probado en `/dashboard/survey`; falta la aplicación, que es trabajo de campo, no de código.
2. **Captura de la UI de MLflow** para `research/docs/architecture/mlflow-runtime.png`. El
   contenido está generado y verificado; falta la captura de pantalla.
3. **Re-medir D5 con cliente y servidor separados.** La cifra actual se tomó con el generador
   de carga en la misma máquina que la API, lo que hay que declarar en el Capítulo IV.
4. **T10 sigue abierto como decisión de redacción:** D1 y D4 se miden sobre drift inducido en
   datos sintéticos y D3 sobre el RBA real. La justificación está escrita en
   `research/docs/trazabilidad-dimensiones.md`; falta llevarla al Capítulo III.

### 10.6 Dónde está cada cosa

```
research/docs/experiments/     11 documentos fechados + CSV de carga y de barridos
research/docs/architecture/    8 diagramas (.mmd + .svg + .png)
research/docs/trazabilidad-dimensiones.md   la tabla que enlaza matriz ↔ código
.claude/01-TESIS.md          puente académico (D1-D6, fórmulas, C4, mapeo a capítulos)
.claude/00-PROYECTO.md            operación (reglas, cómo correr, cómo retomar)
```

Comandos para regenerar toda la evidencia: `.claude/00-PROYECTO.md` §5.
