# Piloto SIMULADO de la encuesta del Anexo 2: validación del instrumento (D6)

> **Simulación, no medición.** Las respuestas las generó un asistente de IA a partir de 12 perfiles de evaluador. Sirven para probar el instrumento y este análisis; **no** son evidencia de HE4 ni sustituyen al ISA oficial, que sale solo de respuestas reales.

**Fecha de medición:** 2026-09-26
**Dimensión:** D6 · Soporte a la decisión
**Fuente:** `research/docs/experiments/2026-09-26-encuesta-piloto-simulado.csv`
**Generado por:** `research/ml/survey_stats.py` · valor neutral = 3,0

---

## 1. Muestra y fiabilidad

| Concepto | Valor |
|---|---|
| Encuestados (n) | **12** |
| Ítems (K) | 19 |
| **ISA** = (Σxi/(n×19×5))×100 | **73,42 %** |
| **α de Cronbach global** | **0,8795** — ≥ 0,70 (aceptable) |

## 2. Descriptivos y fiabilidad por dimensión

| Dim | Nombre | Ítems | Media | SD | α |
|---|---|---|---|---|---|
| **D1** | Monitoreo de concept drift | 1,2 | 3,375 | 0,495 | 0,7273 |
| **D2** | Reentrenamiento automático | 3,4,5 | 3,333 | 0,586 | 0,2321 |
| **D3** | Desempeño predictivo | 6,7,8 | 3,278 | 0,513 | 0,3879 |
| **D4** | Recuperación ante drift | 9,10 | 3,542 | 0,509 | 0,9160 |
| **D5** | Viabilidad operativa | 11,12,13 | 4,278 | 0,615 | 0,7071 |
| **D6** | Soporte a la decisión (explicabilidad) | 14,15,16,17,18,19 | 3,875 | 0,627 | 0,7337 |

La media y la desviación se calculan agrupando todas las respuestas a los ítems de la dimensión, igual que `statsByDimension()` del frontend, para que la consola y este documento no reporten números distintos.

## 3. Normalidad (Shapiro-Wilk sobre las diferencias)

Diferencia = puntuación del encuestado en la dimensión − 3,0 (valor neutral de la escala).

| Dim | W | p | ¿Normalidad? |
|---|---|---|---|
| **D1** | 0,7641 | 0,0038 | no |
| **D2** | 0,9473 | 0,5976 | sí |
| **D3** | 0,7373 | 0,0020 | no |
| **D4** | 0,6988 | 0,0008 | no |
| **D5** | 0,8286 | 0,0202 | no |
| **D6** | 0,9323 | 0,4051 | sí |

## 4. Contraste de hipótesis

**Prueba principal: Wilcoxon de rangos con signo**, fijada de antemano (n < 30). La t pareada se reporta como referencia, no decide.

| Dim | n efectivo | W | p (Wilcoxon) | r = Z/√N | t | p (t) | d de Cohen |
|---|---|---|---|---|---|---|---|
| **D1** | 6 | 0,0 | 0,0312 | 0,919 | 3,000 | 0,0121 | 0,866 |
| **D2** | 9 | 3,0 | 0,0234 | 0,787 | 3,071 | 0,0106 | 0,886 |
| **D3** | 6 | 0,0 | 0,0312 | 0,927 | 3,079 | 0,0105 | 0,889 |
| **D4** | 7 | 0,0 | 0,0156 | 0,956 | 3,767 | 0,0031 | 1,087 |
| **D5** | 12 | 0,0 | 0,0005 | 0,897 | 12,894 | 0,0000 | 3,722 |
| **D6** | 12 | 0,0 | 0,0005 | 0,890 | 9,280 | 0,0000 | 2,679 |

Nivel de significancia declarado: α = 0,05. Interpretación de r: 0,10 pequeño · 0,30 mediano · 0,50 grande.

## 5. Reproducir

```bash
python -m research.ml.survey_stats --simulated --date 2026-09-26 --csv research/docs/experiments/2026-09-26-encuesta-piloto-simulado.csv
```
