# Escenario de adaptación en runtime con drift natural del RBA

**Fecha de medición:** 2026-09-26
**Dimensión:** D1 · detección (ADWIN) y D2 · reentrenamiento (TPM, Tad), en aislado
**Comando:**

```bash
python -m research.ml.adaptive.runtime_scenario --measure 2,5,9,14,20,26 --before 9 --after 26 --n 1500 --seed 42
```

Accesos del RBA: 7–21 jun 2020, cuando el modelo aún acierta (AUPRC 0,477), seguidos de 1–8 ene 2021, con drift natural (AUPRC 0,208).

Cada acceso entra al loop como si un analista lo hubiera etiquetado con su valor real (`is_attack_ip`). Es **el mismo código de la API** (`AdaptiveLoop`, ADWIN, champion-challenger con gate estricto) en un directorio temporal: una promoción no toca el modelo servido. La consola lo ejecuta desde el panel «Adaptación en runtime».

| Concepto | Valor |
|---|---|
| Accesos reproducidos | 3000 (1500 antes del cambio) |
| Error medio del campeón antes del cambio | 0,2121 |
| Error medio del campeón después del cambio | 0,3975 |
| Error medio tras la primera promoción | 0,1367 |
| AUPRC tras la promoción (1286 accesos, 120 ataques) | campeón 0,3118 · adaptado 0,2965 |
| AUC-ROC tras la promoción | campeón 0,8197 · adaptado 0,8403 |
| Primera detección de ADWIN | evento 1663 (+163 respecto del cambio) |
| Ciclos champion-challenger | 2 con retador · 1 promovido |
| TPM del escenario | 50,0 % |
| Modelo final | `xgboost-feedback-1714ev-20260926230159` |
| Duración de la reproducción | 9,3 s |

| Evento | Veredicto | AUC campeón | AUC retador | Tad |
|---|---|---|---|---|
| 1663 | rejected | 0,8717 | 0,8660 | — |
| 1713 | promoted | 0,8609 | 0,8619 | 0,98 s |

El primer retador ganó el gate por +0,001 de AUC sobre el 30 % más reciente del feedback; el gate estricto no exige margen. Al promover, su tramo de entrenamiento tenía 0 accesos posteriores al cambio de época.

Desde la promoción, el campeón original sigue puntuando en la sombra los mismos 1286 accesos (120 ataques): el modelo adaptado mejora el AUC (+0,021) pero no el AUPRC (−0,015).

El error medio baja tras la promoción también porque el retador, entrenado sin `scale_pos_weight`, sale calibrado a la prevalencia: la mejora se juzga con AUPRC y AUC sobre los mismos accesos, no con el error. El Tad de la tabla es tiempo de cómputo de la reproducción; en operación lo domina el ritmo de etiquetado (un ciclo cada 50 etiquetas).

Estas cifras describen el escenario de demostración. Las de D2 que cita la tesis siguen siendo las de `2026-08-17-loop-runtime-promocion-rechazo.md`.
