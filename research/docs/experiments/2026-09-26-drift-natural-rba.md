# Drift natural en el RBA: el modelo servido se degrada con el tiempo

**Fecha de medición:** 2026-09-26
**Dimensión:** D1 · Monitoreo de concept drift (y D3 por ventana temporal)
**Artefacto:** `xgboost-is_attack_ip-scale_pos_weight-freq-1.1.0` (entrenado con los accesos de febrero de 2020)
**Comando:**

```bash
python -m research.ml.adaptive.runtime_scenario --measure 2,5,9,14,20,26 --before 9 --after 26 --n 1500 --seed 42
```

D1 y D4 se midieron con drift **inducido** sobre el generador sintético, porque el RBA no trae el punto de quiebre marcado. Esta medición no induce nada: puntúa ventanas de 1 M de accesos del propio RBA, repartidas a lo largo del año, con el modelo servido tal cual.

| Ventana | Desde | Hasta | Prevalencia de ataque | AUPRC | AUC-ROC | ASN no vistos en train | … entre los ataques |
|---|---|---|---|---|---|---|---|
| 2 | 2020-02-29 | 2020-03-15 | 9,30 % | 0,4627 | 0,8911 | 0,4 % | 0,3 % |
| 5 | 2020-04-11 | 2020-04-25 | 9,80 % | 0,4358 | 0,8812 | 0,3 % | 0,3 % |
| 9 | 2020-06-07 | 2020-06-21 | 9,36 % | 0,4775 | 0,8959 | 0,3 % | 0,6 % |
| 14 | 2020-08-16 | 2020-08-30 | 9,55 % | 0,4567 | 0,8857 | 0,4 % | 0,3 % |
| 20 | 2020-11-05 | 2020-11-17 | 10,00 % | 0,3043 | 0,8249 | 5,4 % | 1,5 % |
| 26 | 2021-01-01 | 2021-01-08 | 8,59 % | 0,2076 | 0,7053 | 3,6 % | 6,8 % |

La prevalencia se mantiene estable y el AUPRC cae de 0,477 a 0,208 en 2021-01: el modelo pierde capacidad de separar los ataques sin que cambie cuántos hay. Los ASN que no existían en el entrenamiento llegan al 3,6 % de los accesos (6,8 % de los ataques): la novedad explica una parte menor; el grueso apunta a que las mismas señales dejan de indicar ataque (drift de concepto). Es la situación para la que existe el loop adaptativo, medida sin inducir nada. La ventana de febrero de 2020 no se incluye porque contiene el tramo de entrenamiento.
