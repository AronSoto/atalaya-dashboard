# Análisis de la encuesta del Anexo 2: ISA, fiabilidad y contraste de HE4 (D6)

**Fecha de medición:** 2026-09-26
**Dimensión:** D6 · Soporte a la decisión
**Fuente:** `research/data/survey_responses.csv`
**Generado por:** `research/ml/survey_stats.py` · valor neutral = 3,0

---

## 1. Muestra y fiabilidad

| Concepto | Valor |
|---|---|
| Encuestados (n) | **12** |
| Ítems (K) | 19 |
| **ISA** = (Σxi/(n×19×5))×100 | **78,33 %** |
| **α de Cronbach global** | **0,8255** — ≥ 0,70 (aceptable) |
| Registro en la consola | 12 respuestas en 15,6 min |
| Intervalo mínimo entre envíos | 34 s (1,8 s por ítem) |
| Intervalo mediano entre envíos | 98 s |

Control de calidad del registro. Si cada persona respondió directamente en la consola del mismo equipo, el intervalo entre dos envíos acota el tiempo que tuvo la segunda para leer y contestar los 19 ítems; si las respuestas se transcribieron desde papel, esos tiempos miden la transcripción.

> **Nota (2026-10-02).** Estos tiempos miden la transcripción de la lista a la consola, no la
> aplicación; la tesis no los cita.
>
> **Restauración (2026-10-02).** La base de la consola se perdió al formatear el equipo. Las 12
> respuestas se volvieron a cargar por `POST /api/survey` desde la tabla del Anexo 7 de la tesis v3,
> que las reproduce ítem por ítem. Recalculado con el comando de la §5, el análisis coincide en todas
> sus cifras con este documento; solo cambia el control del registro, porque la restauración las
> cargó en el mismo segundo.

## 2. Descriptivos y fiabilidad por dimensión

| Dim | Nombre | Ítems | Media | SD | α |
|---|---|---|---|---|---|
| **D1** | Monitoreo de concept drift | 1,2 | 3,833 | 0,702 | 0,6600 |
| **D2** | Reentrenamiento automático | 3,4,5 | 4,028 | 0,696 | 0,6571 |
| **D3** | Desempeño predictivo | 6,7,8 | 3,833 | 0,775 | 0,5565 |
| **D4** | Recuperación ante drift | 9,10 | 3,625 | 0,711 | 0,7306 |
| **D5** | Viabilidad operativa | 11,12,13 | 4,083 | 0,732 | 0,7664 |
| **D6** | Soporte a la decisión (explicabilidad) | 14,15,16,17,18,19 | 3,944 | 0,690 | 0,5864 |

La media y la desviación se calculan agrupando todas las respuestas a los ítems de la dimensión, igual que `statsByDimension()` del frontend, para que la consola y este documento no reporten números distintos.

## 3. Normalidad (Shapiro-Wilk sobre las diferencias)

Diferencia = puntuación del encuestado en la dimensión − 3,0 (valor neutral de la escala).

| Dim | W | p | ¿Normalidad? |
|---|---|---|---|
| **D1** | 0,8734 | 0,0723 | sí |
| **D2** | 0,9284 | 0,3631 | sí |
| **D3** | 0,9355 | 0,4425 | sí |
| **D4** | 0,8655 | 0,0573 | sí |
| **D5** | 0,9684 | 0,8929 | sí |
| **D6** | 0,9403 | 0,5013 | sí |

## 4. Contraste de hipótesis

**Prueba principal: Wilcoxon de rangos con signo**, fijada de antemano (n < 30). La t pareada se reporta como referencia, no decide.

| Dim | n efectivo | W | p (Wilcoxon) | r = Z/√N | t | p (t) | d de Cohen |
|---|---|---|---|---|---|---|---|
| **D1** | 11 | 2,0 | 0,0039 | 0,843 | 4,690 | 0,0007 | 1,354 |
| **D2** | 12 | 0,0 | 0,0005 | 0,887 | 6,588 | 0,0000 | 1,902 |
| **D3** | 10 | 0,0 | 0,0020 | 0,892 | 5,159 | 0,0003 | 1,489 |
| **D4** | 8 | 0,0 | 0,0078 | 0,903 | 3,362 | 0,0063 | 0,970 |
| **D5** | 11 | 0,0 | 0,0010 | 0,888 | 6,380 | 0,0001 | 1,842 |
| **D6** | 12 | 0,0 | 0,0005 | 0,886 | 8,500 | 0,0000 | 2,454 |

Nivel de significancia declarado: α = 0,05. Interpretación de r: 0,10 pequeño · 0,30 mediano · 0,50 grande.

## 5. Reproducir

```bash
# exportar las respuestas reales (la API de la consola exige la cookie de sesión)
curl -s -b 'atalaya_session=<token>' \
  'http://localhost:3000/api/survey?format=csv&source=real' \
  -o research/data/survey_responses.csv
python -m research.ml.survey_stats --csv research/data/survey_responses.csv
```
