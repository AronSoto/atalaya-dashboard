# Disponibilidad de etiquetas en el loop adaptativo (obs. 3 del jurado)

**Fecha de medición:** 2026-11-17
**Dimensión:** D1 · detección (ADWIN) y D2 · reentrenamiento, en aislado
**Comando:**

```bash
python -m research.ml.adaptive.label_availability
```

Los 3 000 accesos del escenario con drift natural (`backend/app/data/adaptive_scenario.json`, los mismos de `2026-09-26-escenario-adaptacion-rba.md`), el mismo código de la API y el mismo modelo servido. Solo cambia para qué accesos llega la etiqueta y con cuánto retraso. Todo se cuenta en accesos y en etiquetas: el escenario no tiene reloj.

Objetivo del 95 %: 0,95 × 0,4866 (AUPRC del campeón en los 1 500 accesos previos al cambio) = **0,4623**.

| Política | Retraso (accesos) | Semilla | Etiquetas antes / después del cambio | Sin llegar | Error que ve ADWIN antes → después · tasa de ataque etiquetada | Detección: accesos · etiquetas post | Ciclos · promociones | 1.ª promoción: accesos · etiquetas post | Gate de la 1.ª promoción: AUC campeón/retador · AUPRC campeón/retador | Tras la promoción: accesos · AUPRC campeón/adaptado | ¿Alcanza el 95 %? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniforme 100 % | 0 | — | 1 500 / 1 500 | 0 | 0,2121 → 0,3993 · 9,3 % → 12,2 % | +163 · 164 | 2 · 1 | +213 · 214 | 0,8609/0,8619 · 0,4534/0,4236 | 1 286 · 0,3118/0,2965 | no |
| uniforme 50 % | 0 | 42 | 758 / 756 | 0 | 0,2191 → 0,4138 · 9,1 % → 9,0 % | +268 · 138 | 6 · 1 | +744 · 388 | 0,7749/0,7793 · 0,2726/0,3088 | 755 · 0,3535/0,3618 | no |
| uniforme 50 % | 0 | 7 | 752 / 744 | 0 | 0,2108 → 0,4131 · 8,9 % → 10,3 % | +254 · 144 | 2 · 1 | +350 · 194 | 0,8288/0,8452 · 0,3838/0,3479 | 1 149 · 0,3134/0,3287 | no |
| uniforme 50 % | 0 | 2026 | 712 / 785 | 0 | 0,2081 → 0,4132 · 8,2 % → 12,3 % | +219 · 120 | 3 · 1 | +403 · 220 | 0,8370/0,8398 · 0,4780/0,4652 | 1 096 · 0,3174/0,3578 | no |
| uniforme 30 % | 0 | 42 | 449 / 463 | 0 | 0,2390 → 0,4041 · 8,5 % → 8,2 % | +618 · 191 | 3 · 1 | +921 · 291 | 0,7934/0,8578 · 0,3859/0,4503 | 578 · 0,3343/0,3879 | no |
| uniforme 30 % | 0 | 7 | 448 / 451 | 0 | 0,2275 → 0,4187 · 9,6 % → 11,2 % | +529 · 160 | 1 · 1 | +529 · 160 | 0,8055/0,8086 · 0,4241/0,3515 | 970 · 0,3462/0,3514 | no |
| uniforme 30 % | 0 | 2026 | 419 / 466 | 0 | 0,2078 → 0,4259 · 9,1 % → 9,1 % | +268 · 93 | 2 · 1 | +446 · 143 | 0,7949/0,7951 · 0,3423/0,3153 | 1 053 · 0,3223/0,3398 | no |
| uniforme 10 % | 0 | 42 | 145 / 149 | 0 | 0,2559 → 0,4054 · 7,6 % → 6,7 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| uniforme 10 % | 0 | 7 | 149 / 151 | 0 | 0,2379 → 0,4429 · 10,7 % → 8,6 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| uniforme 10 % | 0 | 2026 | 147 / 145 | 0 | 0,2095 → 0,3895 · 7,5 % → 13,8 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| revisados (riesgo ≥ 0,73) | 0 | — | 367 / 598 | 0 | 0,6024 → 0,6716 · 32,4 % → 21,4 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| uniforme 100 % | 100 | — | 1 500 / 1 500 | 100 | 0,2121 → 0,3993 · 9,3 % → 12,2 % | +263 · 164 | 2 · 1 | +313 · 214 | 0,8609/0,8619 · 0,4534/0,4236 | 1 186 · 0,3179/0,3022 | no |
| uniforme 50 % | 100 | 42 | 758 / 756 | 47 | 0,2191 → 0,4138 · 9,1 % → 9,0 % | +368 · 138 | 6 · 1 | +844 · 388 | 0,7749/0,7793 · 0,2726/0,3088 | 655 · 0,3570/0,3618 | no |
| uniforme 50 % | 100 | 7 | 752 / 744 | 50 | 0,2108 → 0,4131 · 8,9 % → 10,3 % | +354 · 144 | 2 · 1 | +450 · 194 | 0,8288/0,8452 · 0,3838/0,3479 | 1 049 · 0,3223/0,3388 | no |
| uniforme 50 % | 100 | 2026 | 712 / 785 | 46 | 0,2081 → 0,4132 · 8,2 % → 12,3 % | +319 · 120 | 3 · 1 | +503 · 220 | 0,8370/0,8398 · 0,4780/0,4652 | 996 · 0,3301/0,3714 | no |
| uniforme 30 % | 100 | 42 | 449 / 463 | 34 | 0,2390 → 0,4041 · 8,5 % → 8,2 % | +718 · 191 | 3 · 1 | +1 021 · 291 | 0,7934/0,8578 · 0,3859/0,4503 | 478 · 0,3541/0,4024 | no |
| uniforme 30 % | 100 | 7 | 448 / 451 | 27 | 0,2275 → 0,4187 · 9,6 % → 11,2 % | +629 · 160 | 1 · 1 | +629 · 160 | 0,8055/0,8086 · 0,4241/0,3515 | 870 · 0,3370/0,3530 | no |
| uniforme 30 % | 100 | 2026 | 419 / 466 | 27 | 0,2078 → 0,4259 · 9,1 % → 9,1 % | +368 · 93 | 2 · 1 | +546 · 143 | 0,7949/0,7951 · 0,3423/0,3153 | 953 · 0,3473/0,3557 | no |
| uniforme 10 % | 100 | 42 | 145 / 149 | 11 | 0,2559 → 0,4271 · 7,6 % → 5,8 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| uniforme 10 % | 100 | 7 | 149 / 151 | 15 | 0,2379 → 0,4469 · 10,7 % → 7,3 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| uniforme 10 % | 100 | 2026 | 147 / 145 | 9 | 0,2095 → 0,4051 · 7,5 % → 13,2 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| revisados (riesgo ≥ 0,73) | 100 | — | 367 / 598 | 31 | 0,6024 → 0,6772 · 32,4 % → 20,5 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| uniforme 100 % | 500 | — | 1 500 / 1 500 | 500 | 0,2121 → 0,3993 · 9,3 % → 12,2 % | +663 · 164 | 2 · 1 | +713 · 214 | 0,8609/0,8619 · 0,4534/0,4236 | 786 · 0,3423/0,3131 | no |
| uniforme 50 % | 500 | 42 | 758 / 756 | 246 | 0,2191 → 0,4138 · 9,1 % → 9,0 % | +768 · 138 | 6 · 1 | +1 244 · 388 | 0,7749/0,7793 · 0,2726/0,3088 | 255 · 0,4027/0,3400 | no |
| uniforme 50 % | 500 | 7 | 752 / 744 | 247 | 0,2108 → 0,4131 · 8,9 % → 10,3 % | +754 · 144 | 2 · 1 | +850 · 194 | 0,8288/0,8452 · 0,3838/0,3479 | 649 · 0,3572/0,3505 | no |
| uniforme 50 % | 500 | 2026 | 712 / 785 | 266 | 0,2081 → 0,4132 · 8,2 % → 12,3 % | +719 · 120 | 3 · 1 | +903 · 220 | 0,8370/0,8398 · 0,4780/0,4652 | 596 · 0,3387/0,3501 | no |
| uniforme 30 % | 500 | 42 | 449 / 463 | 155 | 0,2390 → 0,4041 · 8,5 % → 8,2 % | +1 118 · 191 | 3 · 1 | +1 421 · 291 | 0,7934/0,8578 · 0,3859/0,4503 | 78 · 0,4130/0,4068 | no |
| uniforme 30 % | 500 | 7 | 448 / 451 | 147 | 0,2275 → 0,4187 · 9,6 % → 11,2 % | +1 029 · 160 | 1 · 1 | +1 029 · 160 | 0,8055/0,8086 · 0,4241/0,3515 | 470 · 0,3520/0,3706 | no |
| uniforme 30 % | 500 | 2026 | 419 / 466 | 149 | 0,2078 → 0,4259 · 9,1 % → 9,1 % | +768 · 93 | 2 · 1 | +946 · 143 | 0,7949/0,7951 · 0,3423/0,3153 | 553 · 0,3479/0,3578 | no |
| uniforme 10 % | 500 | 42 | 145 / 149 | 50 | 0,2559 → 0,4738 · 7,6 % → 5,1 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| uniforme 10 % | 500 | 7 | 149 / 151 | 58 | 0,2379 → 0,4472 · 10,7 % → 6,5 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| uniforme 10 % | 500 | 2026 | 147 / 145 | 47 | 0,2095 → 0,4189 · 7,5 % → 12,2 % | sin alerta | 0 · 0 | — | — | — | sin promoción |
| revisados (riesgo ≥ 0,73) | 500 | — | 367 / 598 | 185 | 0,6024 → 0,6828 · 32,4 % → 19,6 % | sin alerta | 0 · 0 | — | — | — | sin promoción |

Detección y promoción se expresan en accesos puntuados desde el cambio de época (negativo: antes del cambio, falsa alarma) y en etiquetas de accesos posteriores al cambio recibidas hasta ese momento. «Tras la promoción» compara, sobre los mismos accesos puntuados desde la primera promoción, el campeón original en la sombra y el modelo vigente. El error que ve ADWIN es la media de `prediction_error` (`abs(riesgo − etiqueta)`, 4 decimales) de las etiquetas que recibe mientras el campeón original sigue vigente, separadas por la época del acceso; la tasa de ataque es la fracción de esas etiquetas que son ataque.

**Control.** La fila «uniforme 100 %» sin retraso reproduce exacto el escenario publicado
(`2026-09-26-escenario-adaptacion-rba.md`): alerta a +163, promoción a +213 con AUC 0,8609/0,8619,
y 1 286 accesos posteriores con AUPRC 0,3118/0,2965. El AUPRC del gate (0,4534/0,4236) coincide con
`2026-11-17-observaciones-jurado.md` §2.2. El CSV trae todas las columnas
([`2026-11-17-disponibilidad-etiquetas.csv`](2026-11-17-disponibilidad-etiquetas.csv)).

## Lectura

Esta sección se escribió a mano sobre las cifras de la tabla; el script genera lo anterior.

1. **El retraso desplaza los tiempos, no las decisiones.** Con la misma fracción y semilla, ADWIN
   alerta con la misma cantidad de etiquetas y el gate compara los mismos modelos con el mismo
   AUC; la alerta y la promoción llegan exactamente `d` accesos después. Con todas las etiquetas,
   la alerta cae en +163, +263 y +663 y la promoción en +213, +313 y +713 para `d` = 0, 100 y 500.
   El modelo adaptado alcanza a puntuar menos accesos (1 286, 1 186 y 786), y las etiquetas cuyo
   acceso + `d` cae después del último acceso no llegan (hasta 500).
2. **Con menos etiquetas, la alerta y la promoción llegan más tarde en accesos.** Sin retraso, con
   el 50 % etiquetado ADWIN alerta entre +219 y +268 accesos (120 a 144 etiquetas posteriores al
   cambio) y la primera promoción ocurre entre +350 y +744; con el 30 %, la alerta llega entre
   +268 y +618 (93 a 191 etiquetas) y la promoción entre +446 y +921. Con todas, son 164
   etiquetas. Con el 10 % no hubo alerta en ninguna semilla ni retraso, aunque sin retraso
   llegaron entre 145 y 151 etiquetas posteriores al cambio y el error que ve ADWIN subió de
   0,2095–0,2559 a 0,3895–0,4429: sin alerta no hay reentrenamiento.
3. **Si solo se etiquetan los casos que el modelo marca, ADWIN no alerta.** Con la política
   «revisados» (riesgo ≥ 0,73, el umbral de «Verificar MFA») llegan 598 etiquetas posteriores al
   cambio —más que con el 30 % uniforme— y no hay alerta con ningún retraso. Entre los casos
   marcados la mayoría no son ataques, así que el error ya es alto antes del cambio y se mueve
   poco: de 0,6024 a 0,6716 sin retraso, frente a 0,2121 → 0,3993 con todas las etiquetas. El
   cambio aparece de otra forma: los accesos marcados pasan de 367 a 598 y la tasa de ataque
   entre ellos baja del 32,4 % al 21,4 %.
4. **Ninguna configuración alcanza el objetivo del 95 % (0,4623).** El AUPRC más alto del modelo
   adaptado tras la promoción es 0,4068 (30 %, `d` = 500, semilla 42, sobre 78 accesos). Frente
   al campeón en la sombra sobre los mismos accesos, el adaptado queda por encima en 15 de las 21
   configuraciones con promoción y por debajo en 6, entre ellas las tres con todas las etiquetas.
   Los tramos posteriores a la promoción tienen largos distintos, así que esas cifras no se
   comparan entre filas.

**Qué permite afirmar.** Las cifras del escenario en accesos (+163 y +213) suponen que cada acceso
llega etiquetado en el acto. Con etiquetado parcial uniforme, la alerta y la promoción se
desplazan en accesos (hasta +1 118 y +1 421 en esta grilla); el retraso las desplaza exactamente
`d` accesos; y con un etiquetado limitado a los casos que marca el modelo, el detector no alertó
en este escenario. El experimento no mide la cobertura ni el ritmo del etiquetado en operación, ni
traduce accesos a tiempo. [NO DISPONIBLE: cobertura y ritmo reales del etiquetado en operación.]
