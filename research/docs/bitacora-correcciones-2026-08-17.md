# Bitácora de correcciones — F1–F15 (17-ago) y G1–G12 (22-ago)

> Cierre del backlog de auditoría que vivía en `.claude/03-CORRECCIONES.md` (gitignored, ya
> eliminado). Este archivo es el rastro **versionado**: qué se corrigió, con qué evidencia y qué
> quedó abierto. Misma razón que motivó F3: lo que solo existe en `.claude/` no existe.
>
> **Resultado de la tanda F:** 15 correcciones · **30 de 30** criterios en verde.
> **Resultado de la tanda G (§6):** 10 de 12 aplicadas; 2 quedan fuera del código.
> **113 tests** (44 backend · 43 research · 26 Vitest).

---

## 1. Qué se corrigió, con su evidencia

| # | Corrección | Cómo se cerró | Evidencia |
|---|---|---|---|
| **F1** | Fuga SMOTE → Optuna en `export_model.py` | Se pasa el train crudo y `use_smote=True`; el balanceo ocurre tras el holdout. Test de regresión que falla con el código viejo (`assert 6274 == 3200`) | `2026-08-17-smote-vs-scale-pos-weight-v2.md` |
| **F2** | `research/mlruns/` sin versionar | `export_mlruns_summary.py` → CSV (61 runs, 68 columnas) + markdown citable | `mlruns_summary.csv` · `.md` |
| **F3** | La §10 vivía en un directorio ignorado | Extraída con script (sin transcribir) y numeración §10.x intacta | `bitacora-ejecucion-2026-08-15.md` |
| **F4** | `mlruns_portable.py` era un no-op en Windows | Reescribe a rutas **relativas**; 64 metas, 0 absolutas, artefactos resuelven | docstring del script |
| **F5** | Loop runtime sin corrida real ni captura | Rechazo (0,5462 vs 0,5109) y promoción (0,4789 vs 0,9989) sobre 3 362 eventos, en estado aislado | `2026-08-17-loop-runtime-promocion-rechazo.md` · 2 PNG |
| **F6** | AUPRC 0,4511 huérfano | `evaluate_served.py` mide el artefacto servido sin reentrenar: **0,4510991842** | `2026-08-17-modelo-servido-auprc.md` |
| **F7** | Dos AUPRC sin explicar | Oficial declarado (**0,4846**) y los cuatro valores en circulación explicados; `train.py` ya registra `freq_cols` | `trazabilidad-dimensiones.md` |
| **F8** | Barrido sin CSV y `rule_ceiling` sin salida | Un CSV por nivel (1/10/25/40) y `--out` que emite CSV+markdown fechados | `load_20260817_*` · `2026-08-17-techo-oracle-*` |
| **F9** | Datos de metodología inexistentes | Dos poblaciones, cronograma de 16 semanas y presupuesto de S/ 21 400 | `metodologia-datos.md` |
| **F10** | Sin análisis inferencial | `survey_stats.py`: Shapiro-Wilk, Wilcoxon (principal), t pareada, tamaños de efecto y α de Cronbach | 8 tests + paridad con el frontend |
| **F11** | El generador `sign_flip` sin respaldo | `--both` corre los dos generadores y emite una tabla con el techo oracle | `2026-08-17-generadores-drift.md` |
| **F12** | LP95 sin escenario declarado | Referencia: `/score`, 25 usuarios → **13 ms**. Mezcla 87 → **64 ms** al sacar la inferencia del lock | `2026-08-17-carga-lp95-th.md` |
| **F13** | `drift_injection` sin tests | 7 tests: concept shift, covariate shift, `switch_points`, régimen recurrente, gradual, modo inválido, no-mutación | `test_drift_injection.py` |
| **F14** | §10.1 marcaba 22/22 en verde | T6 y T21 con reservas, T10 añadida (no estaba en la tabla) | `bitacora-ejecucion-2026-08-15.md` §10.1 |
| **F15** | Conteo de tests divergente | Verificado 44 · 43 · 26 y comando de conteo en el `README.md` de la raíz | `README.md` |

## 2. Lo que cambió de significado (no citar a la antigua)

1. **El «2,3× mejor» de `scale_pos_weight` frente a SMOTE era artefacto de la fuga.** Corregida,
   las dos ramas detectan exactamente los mismos 217 de 5 188 fraudes en configuración base; en la
   servida la ventaja es 1,08×. La decisión no cambia, pero la sostiene el argumento **estructural**
   (SMOTE obliga a imputar el RTT), no el empírico.
2. **HE3 pasa de «parcialmente respaldada» a respaldada.** Con el escenario de referencia declarado,
   el LP95 cumple en los cuatro niveles medidos. Las cifras del 15-ago se tomaron **antes** de los
   dos arreglos de rendimiento que esa misma sesión documentó.
3. **D2 · TPM = 50 %**, no 100 %: una promoción de dos ciclos con gate estricto. Rechazar al retador
   entrenado sobre ruido es el comportamiento correcto; el Capítulo IV debe presentar el denominador.
4. **`independent` no recupera en 2 de 3 semillas**, y en una de ellas el techo oracle **sí** era
   alcanzable — es un límite real de la capa adaptativa, no del generador, y está anotado como tal.

## 3. Decisiones tomadas al aplicar, que conviene revisar

| Dónde | Qué se decidió | Por qué |
|---|---|---|
| **F4** | Escribir `./mlruns/<id>` en lugar del `./<id>` que pedía el backlog | Se midió sobre un store de prueba: con `./<id>` la UI lista los experimentos pero `list_artifacts()` devuelve **vacío**. La forma elegida resuelve con el comando documentado |
| **F12** | `submit_feedback` ya no puntúa dentro del lock del loop | La inferencia no toca estado compartido y era lo que serializaba `/feedback`. Único cambio de comportamiento del backend en la tanda; no altera contratos |
| **F10** | El contraste es contra el valor **neutral 3** de la escala Likert | El instrumento se aplica una vez: no hay medida pre/post que aparear. Queda declarado antes de recolectar |
| **F9** | Se mantuvo el cronograma julio–octubre y se declaró una fase preparatoria previa | El repositorio arranca el **2026-05-18**; taparlo sería peor. Si se prefiere cubrir todo, son 22 semanas y cambia la carátula |
| **F1/F6** | Todas las comparaciones se corren con `--out` a un directorio temporal | El comando original sobrescribía `scorer.joblib`, el modelo servido |

## 4. Lo que sigue pendiente (no es de estas correcciones)

1. **Aplicar el cuestionario del Anexo 2 al staff.** Único indicador de la matriz sin dato: sin
   respuestas no hay ISA ni α. El instrumento y el análisis ya están listos; falta trabajo de campo.
   `survey_stats.py` emite su documento fechado en cuanto exista el CSV.
2. **Re-medir D5 con cliente y servidor en máquinas separadas.** La medición actual comparte
   hardware con el generador de carga y hay que declararlo en el Capítulo IV.
3. **Llevar al Capítulo III la justificación de la asimetría sintético/real** (T10): D1 y D4 sobre
   drift inducido, D3 sobre el RBA real.
4. **Dos documentos narrativos** en `experiments/` (`2026-07-16-rtt-default-shap-finding.md` y
   `2026-07-17-runtime-mlops-loop.md`) no declaran dimensión ni comando: son notas de hallazgo, no
   mediciones. Si se van a citar en la tesis, conviene etiquetarles la dimensión.

## 5. Cómo se verifica todo esto

```bash
# las tres suites (el conteo se cita desde aquí, no a mano)
cd backend && python -m pytest -q                    # 44
python -m pytest research/tests -q                   # 42
cd frontend && pnpm run test                         # 26

# QA de la evidencia: enlaces, cifras contra sus CSV, rutas del store, docs superados
python -m pytest research/tests/test_evidence_integrity.py -v
```

`test_evidence_integrity.py` es la red que queda puesta: vigila que los documentos y los datos que
citan no se desincronicen otra vez. Cada uno de sus nueve tests corresponde a una forma real en que
este repositorio se contradijo a sí mismo.

---

# 6. Segunda tanda: G1–G12 (2026-08-22)

Auditoría de Claude Cowork tras redactar los Capítulos I a III (89 páginas). Llegó como
`04-PENDIENTES.md` en la raíz, **ya eliminado**: esta sección es su rastro versionado. El objetivo
ya no era corregir defectos, sino **que el repositorio no contradiga un capítulo ya escrito**.

## 6.1 Qué se aplicó

| # | Corrección | Cómo se cerró |
|---|---|---|
| **G1·G2** | El repo declaraba **dos** poblaciones; la matriz aprobada declara **una** | §1 de `metodologia-datos.md` reescrita: población única (staff, n = 9 a 15) y el RBA pasa a **corpus de evaluación** (datos secundarios de acceso público). Alcance real: 3 líneas, no un sweep |
| **G3** | «10 escenarios» de drift | Son **6**. Se publican los **tres** números que el Capítulo IV necesita separados: 6 escenarios · 18 corridas · **30 cambios inducidos** (los recurrentes inducen 3 cada uno), que es de donde sale el `TDD = 23/30` |
| **G4** | El conteo de tests declarado estaba obsoleto | 44 · 43 · 26 = **113** en los cuatro sitios. Y un test nuevo (`test_readme_test_count_matches_reality`) **fija el conteo contra la realidad**: ya se había desincronizado dos veces |
| **G5** | Tres errores de dato | 61 runs en el summary (eran 60); la fecha de la trazabilidad; y el «11 11 %» del doc de F6, que era un **bug de código**: el separador de miles corría después de poner la coma decimal |
| **G6** | Evidencia sin commitear | **Ya estaba hecho**: el commit `310632c` contiene toda la evidencia del 17-ago |
| **G7** | Documentos superados sin banner | Tres banners, no dos: Cowork no vio **`f6_load_test.md`**, el más peligroso (trae el «P95 = 19 ms» que el proyecto prohíbe citar). Y el test ahora **deriva** los pares de las declaraciones «Supera a / Sustituye a», así que no puede volver a quedarse corto |
| **G8** | T6 y T10 con estado desactualizado | Las 22 tareas quedan en ✅, cada una conservando cuál era su reserva y cómo se cerró. También T21, que F4 había cerrado y seguía en ⚠️ |
| **G9** | Sin figuras para el Capítulo IV | `export_figures.py` (4 figuras desde datos medidos) y `capture_console.py` (6 capturas con Playwright). Índice en `research/docs/figures/2026-08-22-indice-figuras.md` |
| **G10** | Numeración de tablas y figuras | Anotada en `research/docs/handoff-capitulo-iv.md` §3.1: el Capítulo IV empieza en la **Tabla 23** y en la **Figura 1** |
| Extra | La tabla de costos no usaba las categorías del Capítulo III | Reagrupada en personal 12 000 / materiales 8 600 / indirectos 800, con el aviso de que los presupuestos de prototipo (3.10.1 y 3.10.2) **desagregan** personal y no se suman al total |

## 6.2 Lo que queda fuera del código

- **G11 · Aplicar el cuestionario.** Trabajo de campo. Falta además el **consentimiento informado**
  por escrito y la sesión de inducción presupuestada en 3.7.1.
- **G12 · Re-medir D5 con cliente y servidor separados.** Opcional; mientras no se haga, el
  Capítulo IV debe repetir la declaración de que el generador comparte máquina con el servicio.

## 6.3 Dos cosas que aprendimos generando las figuras

1. **Las capturas hay que tomarlas desde `localhost`, no desde `127.0.0.1`.** La allowlist de CORS
   declara `localhost:3000`; desde la IP la consola renderiza pero sale «SIN CONEXIÓN» y todos los
   paneles que dependen de la API fallan. La primera tanda salió así.
2. **El panel «Adaptación en runtime» de la captura de drift muestra TPM 0 %** porque los ciclos de
   D2 se ejercitaron en estado aislado, para no sobrescribir el modelo servido. No emparejar esa
   figura con el TPM del 50 %: la evidencia de D2 son las dos capturas de MLflow y su documento.
