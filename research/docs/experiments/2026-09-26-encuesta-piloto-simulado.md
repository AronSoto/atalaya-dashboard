# Piloto simulado del cuestionario del Anexo 2: 12 perfiles de evaluador (D6)

**Fecha:** 2026-09-26
**Dimensión:** D6 · Soporte a la decisión
**Naturaleza:** simulación declarada. **No es una medición** y no contrasta HE4.

> Las 12 respuestas de este documento las redactó un asistente de IA (Claude) interpretando 12
> perfiles de evaluador, después de revisar el comportamiento real de la consola. Sirven para tres
> cosas: probar el instrumento de extremo a extremo, detectar los ítems que un evaluador externo no
> puede contestar, y anticipar cómo se verá el Capítulo IV. El ISA oficial y el α de Cronbach de la
> tesis salen **solo** de respuestas de personas reales (§5).

---

## 1. Por qué un piloto y por qué simulado

Al generalizar el proyecto, la población deja de ser el staff de administradores de una empresa
concreta y pasa a ser un **panel de 12 evaluadores** con perfil de fraude, seguridad o producto
(`research/docs/metodologia-datos.md` §1). Antes de convocarlos conviene saber si el instrumento
funciona en ese contexto. Un piloto simulado lo responde sin gastar la muestra real:

- recorre el flujo completo: formulario → Postgres → `GET /api/survey?format=csv` → análisis;
- revela qué ítems no se pueden contestar en una sesión de laboratorio;
- deja listo el formato de las tablas del capítulo.

Se mantiene el cuestionario de **19 ítems validados**: ninguno menciona a una empresa. Cambian solo
la población y la consigna.

## 2. Cómo se generó

| Paso | Detalle |
|---|---|
| Perfiles | 12, elegidos para cubrir quien decide (analistas, riesgo), quien opera la plataforma (seguridad, IAM, backend, MLOps), quien audita (cumplimiento, investigación) y quien trata con el cliente (soporte, producto) |
| Criterio | Cada perfil puntúa lo que la consola **hace hoy** (umbrales 0,73/0,83, panel SHAP con país y red, página de drift, actas), con ojo crítico: lo que un evaluador externo no puede observar se contesta 3 (neutral) |
| Datos | `2026-09-26-encuesta-piloto-simulado.csv` (con la columna `simulated = true`) |
| Base de datos | `pnpm db:seed` los carga en `survey_responses` con `simulated = true`; la consola los muestra aparte, rotulados «Simulación» |
| Guarda | `survey_stats.py` se niega a calcular el ISA oficial si el CSV trae filas simuladas; el informe del piloto exige `--simulated` |

| Id | Perfil | Media individual |
|---|---|---|
| SIM-01 | Analista de fraude sénior (banca digital) | 3,89 |
| SIM-02 | Analista de fraude junior (fintech) | 4,00 |
| SIM-03 | Ingeniero de seguridad / SOC | 3,37 |
| SIM-04 | Oficial de cumplimiento / auditoría TI | 3,42 |
| SIM-05 | Científico de datos (riesgo) | 3,79 |
| SIM-06 | Ingeniero backend (plataforma de pagos) | 3,68 |
| SIM-07 | Gerente de riesgo operacional | 4,05 |
| SIM-08 | Especialista en autenticación (IAM / RBA) | 3,63 |
| SIM-09 | Soporte al cliente (casos de fraude) | 3,21 |
| SIM-10 | Docente e investigador en seguridad | 3,32 |
| SIM-11 | Product manager (app financiera) | 3,89 |
| SIM-12 | Ingeniero MLOps | 3,79 |

## 3. Resultado del piloto

El análisis completo está en `2026-09-26-encuesta-piloto-simulado-analisis.md` y su CSV:

| Indicador | Piloto simulado |
|---|---|
| ISA | 73,42 % |
| α de Cronbach global | 0,8795 |
| α por dimensión | D1 0,73 · **D2 0,23** · **D3 0,39** · D4 0,92 · D5 0,71 · D6 0,73 |

Estas cifras **no se citan como resultado**: describen respuestas redactadas por una IA. Lo que sí
se puede citar es lo que el piloto enseña del instrumento (§4).

## 4. Lo que el piloto enseña del instrumento

1. **Cuatro ítems presuponen una operación en producción.** El 7 («falsas alarmas dentro de la
   jornada laboral»), el 8 y el 18 («proceso anterior») y el 13 («periodos de mayor carga») no son
   observables en una sesión de evaluación. Casi todos los perfiles los contestan en neutral, sin
   varianza, y eso hunde el α de **D2 (0,23)** y **D3 (0,39)**. Si pasa lo mismo con evaluadores
   reales, el α por dimensión no alcanzará 0,70 aunque el global sí.
   **Qué hacer sin tocar la redacción validada:** una consigna escrita que defina «proceso
   anterior» como *la revisión manual sin puntaje ni explicación*, y una sesión guiada con un
   volumen fijo de casos (`metodologia-datos.md` §4), para que 7, 12 y 13 se vuelvan observables.
2. **La jerga técnica pesa.** ASN, RTT y log-odds aparecen en tres respuestas abiertas. La consola
   ya explica el ASN con un ⓘ y traduce el aporte a la tasa histórica de ataque; conviene repasarlo
   en la inducción.
3. **Las señales de comportamiento pesan poco** (dispositivo nuevo, país distinto al habitual).
   Es cierto y está medido (`2026-09-26-indice-de-riesgo.md` §5): la etiqueta es IP atacante y el
   modelo aprende sobre todo país y red. Hay que decirlo en el Capítulo V como limitación.
4. **Dos críticas ya se atendieron en la consola** al leer el piloto: la ficha dice a la vista que
   el índice estima «IP atacante» (SIM-10) y la barra de riesgo dice qué fracción de su banda eran
   ataques en el test (SIM-05).
5. **Quedan abiertas:** el acta no guarda los umbrales vigentes al decidir (SIM-04); uno de cada
   cuatro accesos pide MFA con la política vigente (SIM-09, SIM-11).

## 5. Aplicación real

El protocolo (perfil de inclusión, consentimiento, sesión guiada, exportación y análisis) está en
`research/docs/metodologia-datos.md` §4. El comando que emite el resultado oficial es:

```bash
curl -s -b "atalaya_session=<token>" "http://localhost:3000/api/survey?format=csv&source=real" \
  -o research/data/survey_responses.csv
python -m research.ml.survey_stats --csv research/data/survey_responses.csv
```

## 6. Reproducir el piloto

```bash
cd frontend && pnpm db:seed    # carga las 12 respuestas con simulated = true
python -m research.ml.survey_stats --simulated --date 2026-09-26 \
  --csv research/docs/experiments/2026-09-26-encuesta-piloto-simulado.csv
```
