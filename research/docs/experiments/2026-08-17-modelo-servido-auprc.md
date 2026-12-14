# Respaldo del modelo servido: AUPRC medido sobre su tramo de test (D3)

**Fecha de medición:** 2026-08-17
**Dimensión:** D3 · Desempeño predictivo
**Corrección:** F6 de `research/docs/bitacora-correcciones-2026-08-17.md`
**Artefacto:** `xgboost-is_attack_ip-scale_pos_weight-freq-1.1.0`
**Comando:**

```bash
python -m research.ml.evaluate_served --csv research/data/raw/rba/rba-dataset.csv --nrows 1000000 --target is_attack_ip
```

No se reentrena nada: se carga el artefacto **tal como lo sirve la API** (sus `feature_cols` y sus mapas de frecuencia) y se mide sobre el último 20 % del stream, que es el tramo que su partición temporal reservó como test. El RTT ausente viaja como `NaN`, igual que en producción.

---

## 1. Condiciones de la corrida

| Concepto | Valor |
|---|---|
| Etiqueta | `is_attack_ip` |
| Eventos cargados | 1 000 000 |
| Eventos de test (último 20 %) | 200 000 |
| Positivos en test | 22 210 (11,11 %) |
| Semilla | no aplica: no hay entrenamiento ni muestreo aleatorio |

## 2. Métricas

| Métrica | Valor |
|---|---|
| **AUPRC** (principal) | **0,4511** |
| AUC-ROC | 0,8727 |
| F1 (umbral 0,5) | 0,4652 |
| Precisión | 0,3122 |
| Recall | 0,9120 |
| **recall@FPR ≤ 1 %** | **0,1670** |

## 3. Contraste con la cifra que se venía citando

`02-EJECUCION.md` §10.4 declaraba **0,4511** sobre 1 000 000 de logins sin documento de respaldo. Medido ahora:

| | AUPRC |
|---|---|
| Citado sin corrida detrás | 0,4511 |
| **Medido aquí** | **0,4511** |
| Δ | < 0,0001 (indistinguible) |

**Queda respaldado.** La diferencia es < 0,0001 (indistinguible), así que la cifra puede citarse apuntando a este documento, que trae el comando, el artefacto exacto y el tamaño del conjunto.
