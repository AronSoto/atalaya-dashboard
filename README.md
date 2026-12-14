# Atalaya — Detección adaptativa de Account Takeover

Prototipo de la tesis (título elegido tras la generalización del 2026-09-26):

> **Diseño e implementación de un sistema adaptativo de detección de fraude por apropiación de
> cuenta (Account Takeover) para mejorar la toma de decisiones durante el análisis de fraude en
> plataformas digitales, bajo CRISP-DM y prácticas de MLOps, 2026**

José Aron Soto Picón · Asesor: Jhonny Edgard Valverde Pardave

Sistema de software para cualquier plataforma con inicio de sesión: puntúa el riesgo de cada
acceso, vigila su propio desempeño con un detector de *concept drift*, se reentrena solo cuando
detecta un cambio y explica cada decisión con SHAP al administrador de fraude. El índice de riesgo
estima si el acceso procede de una IP atacante; qué significa cada banda y con qué umbrales decide
está medido en `research/docs/experiments/2026-09-26-indice-de-riesgo.md`.

<p align="center">
  <img src="research/docs/figures/fig-consola-01-resumen.png" width="760"
       alt="Pantalla de resumen de la consola Atalaya: accesos evaluados, riesgo promedio, accesos recientes con su decisión, calidad de los modelos y casos resueltos">
  <br>
  <sub>Resumen de la consola: cada acceso llega con su índice de riesgo y la decisión del modelo.</sub>
</p>

> 📄 La documentación técnica vive en [backend/Backend.md](backend/Backend.md) y
> [frontend/Frontend.md](frontend/Frontend.md). El plan de tesis y la guía de redacción son
> documentos de trabajo locales en `.claude/` (no versionados).

## Cómo funciona

![Proceso actual con reglas fijas frente al proceso propuesto con Atalaya: índice de riesgo en línea con explicación SHAP, decisión del administrador y bucle MAPE-K de reentrenamiento](research/docs/figures/tesis-v3/fig-proceso-actual-propuesto.png)

Con reglas fijas, nada avisa cuando la regla deja de funcionar y el administrador reconstruye a
mano el motivo de cada alerta. Atalaya puntúa cada inicio de sesión en línea, lo ubica en una banda
(permitir, verificar con MFA o bloquear) y lo explica con SHAP. El administrador decide con esa
explicación, y su etiqueta alimenta un bucle MAPE-K: ADWIN vigila el error del modelo, un retador
se entrena con la retroalimentación y solo se promueve si supera al campeón.

## Resultados

Medidos sobre el [RBA dataset](https://github.com/das-group/rba-dataset). Cada cifra sale de un
experimento fechado en [`research/docs/experiments/`](research/docs/experiments/), y
[`research/docs/trazabilidad-dimensiones.md`](research/docs/trazabilidad-dimensiones.md) dice de cuál.

**Desempeño predictivo.** XGBoost supera a LSTM y al Autoencoder: AUPRC 0,485 frente a una
prevalencia de 0,087, y AUC-ROC 0,891. Por eso es el modelo que se sirve.

![Curvas de precisión-recuperación y ROC de XGBoost, LSTM y Autoencoder](research/docs/figures/tesis-v3/fig-d3-curvas.png)

**Recuperación ante drift.** En el experimento controlado, con un cambio inducido en el evento
15 000, ADWIN alerta en el 16 000, el reentrenamiento entra en el 21 000 y el sistema adaptativo
vuelve al 95 % del AUPRC previo en el 24 000 (TR = 9 000 eventos); el modelo estático no vuelve al
objetivo. Con el drift natural del RBA, el reentrenamiento en runtime no mejoró el AUPRC
([`2026-11-17-observaciones-jurado.md`](research/docs/experiments/2026-11-17-observaciones-jurado.md) §2.3).

![AUPRC por ventana del modelo estático frente al sistema adaptativo, con el cambio inducido, la alerta ADWIN, el reentrenamiento y la recuperación del 95 %](research/docs/figures/tesis-v3/fig-d4-drift-estatico-vs-adaptativo.png)

**Viabilidad operativa.** `/score` responde con un P95 de 13 ms y 184,3 peticiones por segundo a
25 usuarios concurrentes, frente a un criterio de 100 ms. A 40 usuarios, el P95 es de 17 ms y el
throughput de 292 req/s.

![Latencia P50, P95 y P99 y throughput de /score con 1, 10, 25 y 40 usuarios concurrentes](research/docs/figures/tesis-v3/fig-d5-latencia-vs-concurrencia.png)

**Índice de riesgo.** Con los umbrales 0,73 y 0,83, el 71,3 % de los accesos se permite (2,5 % de
ataques en esa banda), el 25,4 % pide verificación con MFA (30,0 %) y el 3,3 % se bloquea (63,0 %).
El país y la red (ASN) de la IP son las señales que más pesan en la explicación.

![Porcentaje de accesos y tasa de ataque en cada banda del índice, con el punto de operación vigente frente a umbrales fijos](research/docs/figures/tesis-v3/fig-d6-indice-bandas.png)

![Peso global de cada señal según SHAP y calibración del índice por decil](research/docs/figures/tesis-v3/fig-d6-indice-senales.png)

**Soporte a la decisión.** Las explicaciones SHAP reconstruyen el índice en el 100 % de 2 000
eventos, y el cuestionario aplicado a 12 personas dio un índice de satisfacción (ISA) de 78,33 %,
con α de Cronbach 0,826.

## La consola

<table>
  <tr>
    <td width="50%"><img src="research/docs/figures/fig-consola-06-caso-shap.png"
      alt="Ficha de una cuenta con la explicación SHAP del acceso: qué señales suben el riesgo y cuánto"></td>
    <td width="50%"><img src="research/docs/figures/fig-consola-03-drift.png"
      alt="Monitoreo de concept drift: modelo estático frente al adaptativo y estado del loop en runtime"></td>
  </tr>
  <tr>
    <td><sub><b>Por qué este riesgo:</b> las señales que suben o bajan el índice, con su tasa histórica de ataque.</sub></td>
    <td><sub><b>Concept drift:</b> estático frente a adaptativo y el escenario de adaptación en runtime.</sub></td>
  </tr>
  <tr>
    <td><img src="research/docs/figures/fig-consola-04-reportes.png"
      alt="Cola de reportes con el riesgo, la decisión, la acción y el motivo de cada caso"></td>
    <td><img src="research/docs/figures/fig-consola-07-acta-reporte.png"
      alt="Acta de un reporte: qué se detectó, por qué, qué se decidió y qué aprendió el modelo"></td>
  </tr>
  <tr>
    <td><sub><b>Reportes:</b> cada caso con su decisión, acción y motivo.</sub></td>
    <td><sub><b>Acta del caso:</b> detectado, por qué, decidido y aprendido.</sub></td>
  </tr>
</table>

Los identificadores de cuenta salen difuminados. El resto de las figuras y cómo se regeneran está en
[`research/docs/figures/2026-08-22-indice-figuras.md`](research/docs/figures/2026-08-22-indice-figuras.md).

## Arquitectura

<p align="center">
  <img src="research/docs/architecture/c4-02-contenedores.png" width="620"
       alt="Diagrama C4 de contenedores: consola Next.js, servicio de ML en FastAPI, PostgreSQL, artefacto del modelo, MLflow y pipeline de investigación">
</p>

```
Next.js (consola) ──HTTP + JWT──> FastAPI (servicio de ML)   /score · /score/explain · /feedback
  login · resumen · usuarios          │                      /adaptive/* · /metrics/*
  reportes · drift · encuesta         └── MLflow (versiones del modelo en runtime)
        │
        ├── middleware.ts: sin cookie de sesión válida no hay /dashboard ni /api
        └── Prisma ──> PostgreSQL   (cuentas, accesos, reportes y encuesta · /api/*)
```

- **Backend (Python):** API REST, scorer de riesgo, SHAP, monitoreo de drift y loop MLOps.
  *El núcleo de la tesis.*
- **Frontend (TypeScript):** consola del administrador y **capa de datos operacional** (Postgres vía
  Prisma). "Python piensa, TypeScript muestra".

## Estructura

```
backend/             API FastAPI (Python) + tests
frontend/            Next.js 15 + TS + Tailwind v4 + Prisma
research/            investigación / ciencia de datos
├── data/            datasets (gitignored)               [ver research/data/README.md]
├── ml/              entrenamiento, drift, evidencia
├── notebooks/       EDA y prototipado
└── docs/            arquitectura, experimentos fechados y figuras del Capítulo IV
```

## Quickstart

### Backend (FastAPI)

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload     # http://localhost:8000/docs
pytest                            # corre los tests
ruff check . ; black --check .    # calidad
```

### Frontend (Next.js)

```powershell
# 1) Postgres arriba (desde la raíz)
docker compose up -d db

cd frontend
copy .env.local.example .env.local   # NEXT_PUBLIC_API_URL y SECRET_KEY (la misma del backend)
copy .env.example .env               # DATABASE_URL (Prisma → Postgres)
pnpm install                         # postinstall: prisma generate
pnpm exec prisma migrate deploy      # crea las tablas
pnpm db:seed                         # 50.000 cuentas, sus accesos y el piloto simulado de la encuesta
pnpm dev                             # http://localhost:3000
```

> Credenciales demo de la consola: **analyst / atalaya-demo**

`SECRET_KEY` tiene que ser la misma en el `.env` de la raíz (firma el JWT) y en
`frontend/.env.local` (la cookie de sesión se valida con ella). Si no coinciden, el login avisa.

### Todo el stack con Docker

```powershell
copy .env.example .env
docker compose up -d                  # db + api + mlflow (reconstruye la imagen en cada up)
docker compose --profile full up -d   # + frontend
```

Postgres se publica en **localhost:5433** (usuario, clave y base `ato`), no en el 5432: así otro
Postgres de la máquina no le quita el puerto. Los servicios llevan `restart: unless-stopped` y vuelven
solos al reiniciar Docker Desktop.

### Conteo de tests

Las tres suites, con el conteo que se cita en la tesis. **Correr desde la raíz**, que es como
corre el CI:

```bash
cd backend && python -m pytest --collect-only -q | grep -E "^tests/" | awk -F': ' '{s+=$2} END {print "backend:", s}'
python -m pytest research/tests -q --collect-only | grep "collected"
cd frontend && pnpm exec vitest run | grep "Tests"
```

Totales al 2026-11-17: **54 backend · 47 research · 31 Vitest = 132** (el 2026-11-17 se añadió la
regresión del feedback por caso; antes, 131). Si un documento cita otro número, este comando manda.

## Endpoints principales

**FastAPI (ML, con JWT salvo `/health` y `/auth/login`):**

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Estado, versión del modelo y umbrales vigentes |
| POST | `/auth/login` | Login → JWT |
| POST | `/score` | Evalúa un evento de login y devuelve índice + decisión |
| POST | `/score/explain` | Explica el índice: contribución SHAP por señal, con país y red reales y su tasa histórica de ataque |
| POST | `/feedback` | Etiqueta del administrador → drift (ADWIN) + reentrenamiento automático |
| POST/GET | `/adaptive/{retrain,status}` | Champion-challenger manual · estado del loop |
| POST | `/adaptive/scenario` | Escenario aislado con drift natural del RBA: detección, ciclos y comparación tras promover; no toca el modelo servido |
| GET | `/metrics/{drift,models}` | Métricas de experimentos |
| GET | `/metrics/risk-index` | Qué contiene cada banda del índice, calibración y peso de cada señal |
| — | `/docs` | OpenAPI / Swagger UI |

**Next.js + Prisma → Postgres (datos operacionales, protegidos por la cookie de sesión):**
`GET /api/users`, `GET /api/users/{id}`, `GET /api/events`, `POST|GET /api/reports`,
`PATCH /api/reports/{id}`, `GET|POST /api/survey`. `POST|DELETE /api/session` abre y cierra la
sesión.

## Skill de diseño (ui-ux-pro-max)

El frontend se construyó con apoyo de skills de diseño. Para instalar `ui-ux-pro-max` (opcional):

```
# Opción A (nativa de Claude Code, recomendada):
/plugin marketplace add nextlevelbuilder/ui-ux-pro-max-skill
/plugin install ui-ux-pro-max@ui-ux-pro-max-skill

# Opción B (CLI):
npm install -g uipro-cli
uipro init --ai claude
```

Su config se ignora en git (ver `.gitignore`).

## Estado

- [x] **F0** Scaffold backend + frontend + infra + CI
- [x] **F1** Pipeline de datos (loader RBA, features ATO, drift injection, preprocess)
- [x] **F2** Baselines (XGBoost, LSTM, Autoencoder) + MLflow
- [x] **F3** Modelo entrenado servido en `/score` (con fallback heurístico)
- [x] **F4** Detección adaptativa: drift (River/ADWIN) + reentrenamiento (estático vs adaptativo)
- [x] **Loop MLOps runtime** feedback → ADWIN → champion-challenger → promoción sin redeploy
- [x] **F6** Prueba de carga: `/score` LP95 = 13 ms a 25 usuarios (< 100 ms) — ver `research/docs/experiments/2026-08-17-carga-lp95-th.md`
- [x] **Postgres + Prisma** 50 000 cuentas seudonimizadas, 209 959 accesos, reportes y encuesta
- [x] **SHAP** «Por qué este riesgo»: acceso analizado, país y red con su tasa histórica de ataque
- [x] **Índice de riesgo medido** umbrales 0,73 / 0,83 elegidos por FPR; bandas, calibración y señales en `/metrics/risk-index`
- [x] **Privacidad** IDs difuminados en la consola, sesión httpOnly validada por middleware, sal fuera del repo
- [x] **Encuesta** instrumento del Anexo 2 + piloto simulado declarado (`2026-09-26-encuesta-piloto-simulado.md`)
- [x] **Aplicación del cuestionario** a 12 miembros del personal de una fintech, confidencial (`research/docs/experiments/2026-09-26-analisis-encuesta.md`)
- [x] **F7** Cierre: tesis redactada y aprobada

## Licencia

El código se publica bajo la licencia [MIT](LICENSE).

Los datos de `backend/app/data/` se derivan del [RBA dataset](https://github.com/das-group/rba-dataset)
de Wiefling et al. (2022), publicado bajo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/),
y el modelo se entrena con él. El dataset original no se incluye en el repositorio.
