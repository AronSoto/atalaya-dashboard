# Atalaya · Cuarzo — Documentación del Frontend

Consola de **Atalaya**, detección adaptativa de fraude por **apropiación de cuenta (ATO)** para
cualquier plataforma con inicio de sesión. Este documento describe el frontend tras el refactor a la
dirección **"Cuarzo"** (minimalismo claro), su **paso a monocromo** del 2026-08-31 y la
generalización del 2026-09-26 (§16).

> Tesis 2026 · Detección adaptativa de ATO. FastAPI expone el scoring, las métricas y el loop
> adaptativo; Postgres (vía Prisma, dentro de Next.js) guarda cuentas, accesos, reportes y encuesta.

---

## 1. Stack técnico

| Pieza | Versión / nota |
|---|---|
| Framework | **Next.js 15** (App Router, Turbopack en dev) |
| UI | **React 19** |
| Estilos | **Tailwind CSS v4** (tokens vía `@theme inline` en `app/globals.css`) |
| Motion | **motion** (Framer) — **una sola librería**; GSAP se eliminó del proyecto |
| Gráficos | **Recharts 3** (la 2 arrastraba `lodash`) |
| Iconos | **@phosphor-icons/react** |
| Banderas | **country-flag-icons** (servidas como archivo, no como barril JS) |
| Avatares | **boring-avatars** (variante `bauhaus`, determinista por nombre) |
| Cargador | **lottie-web** (build `lottie_light`, cargado bajo demanda) |
| Utilidades clase | `clsx` + `tailwind-merge` (`cn()`) |
| Capa de datos | **Prisma** sobre **PostgreSQL**, servida por Route Handlers `app/api/*` |

Gestor de paquetes: **pnpm** (no npm: mezclarlos rompe el lockfile). Scripts: `pnpm dev` ·
`pnpm build` · `pnpm typecheck` · `pnpm lint` · `pnpm format` · `pnpm db:seed` · `pnpm test`.
`predev` y `prebuild` ejecutan `scripts/copy-flags.mjs`; `predev` además avisa si Postgres no
responde (`scripts/check-db.mjs`).

---

## 2. Dirección de diseño — "Cuarzo"

Minimalismo claro y operativo: lienzo gris neutro, superficies blancas, filete de 1 px, esquinas
generosas y **cero color de marca**. La jerarquía la cargan el peso, el relleno y el borde.

Tres ideas gobiernan el sistema:

1. **El color es escaso — y desde el 2026-08-31, exclusivo.** Los únicos tres colores del producto
   son permitir, verificar y bloquear. Todo lo demás es tinta y papel. Si algo tiene color, es
   riesgo; si no lo tiene, no lo es.
2. **La marca no compite con el riesgo.** Antes se resolvía alejando el acento del verde/ámbar/rojo
   (era la corrección del teal de julio de 2026, casi idéntico al verde de «permitir»). Ahora el
   problema no puede volver: **`accent` es la propia tinta** (`#0b0b0b`), así que no queda ningún
   tono de marca con el que confundirse.
3. **Nada afirma lo que no sabe.** Ningún indicador, cifra o atajo se escribe a mano: o está atado
   a su fuente, o no se muestra. Es la regla 5 de `00-PROYECTO.md` aplicada a la interfaz.

> Se descartaron dos direcciones alternativas ("Papel", editorial cálido con serif y sin acento
> cromático; "Grafito", denso y reglado con modo oscuro real) en un documento comparativo con la
> misma maqueta renderizada tres veces. Aron eligió Cuarzo el 2026-08-30.
>
> **El 2026-08-31 Cuarzo pasó a monocromo** por decisión de Aron («que fueran los predominantes el
> negro y blanco»). No es una dirección nueva: la escala de superficies, la tipografía, la geometría
> y las reglas siguen siendo las mismas; lo que cambia es que el azul pizarra `#2C4A7C` desaparece y
> el acento pasa a ser tinta. El efecto medible es que **el semáforo de riesgo es ahora lo único
> cromático de la pantalla**.

---

## 3. Sistema de diseño (`app/globals.css`)

Todo el sistema son tokens. No hay ni un valor arbitrario de tamaño, radio o color en `app/` ni en
`components/`: verificable con `grep -rE "text-\[[0-9.]+px\]|rounded-\[|#[0-9a-fA-F]{6}"`.

### 3.1 Color

```
Superficies   canvas #f4f4f4 · surface #ffffff · surface-2 #ececec (plano hundido)
Filetes       line #e2e2e2 (separa) · line-2 #d6d6d6 (separa sobre surface-2)
              line-strong #7d7d7d (identifica un control)
Tinta         ink #0b0b0b · ink-2 #3d3d3d · ink-3 #666666
Acento        accent #0b0b0b (= ink) · accent-2 #2e2e2e (hover: aclara) · accent-ink #ffffff
              accent-soft #e0e0e0 (seleccionado)
Riesgo        ok #2f6141 / ok-bg #e8f0ea · warn #7d5c0a / warn-bg #faf0d8 · bad #93312d / bad-bg #f9e9e8
Series        chart-1 #0b0b0b · chart-2 #4a4a4a · chart-3 #757575 · chart-4 #949494
              chart-grid #cfcfcf
Velo          overlay rgba(11,11,11,0.38)
Carga         skeleton #dcdcdc
```

**Contraste verificado** (luminancia relativa WCAG, recalculado sobre los valores de hoy):

| Token | surface | canvas | surface-2 | Umbral | Estado |
|---|---|---|---|---|---|
| `ink` | 19,68 | 17,90 | 16,66 | 4,5 | ✅ |
| `ink-2` | 10,86 | 9,88 | 9,19 | 4,5 | ✅ |
| `ink-3` | 5,74 | 5,22 | 4,86 | 4,5 | ✅ |
| `line-strong` (borde de control) | 4,12 | 3,74 | 3,48 | 3,0 | ✅ (3,12 sobre `accent-soft`) |
| `ok` / `warn` / `bad` sobre su `*-bg` | 6,22 / 5,44 / 6,57 | — | — | 4,5 | ✅ |
| `accent-ink` sobre `accent` | 19,68 | — | — | 4,5 | ✅ |
| `chart-1..4` sobre blanco | 19,68 / 8,86 / 4,61 / **3,03** | — | — | 3,0 | ✅ |

Escalones de tinta: `ink`→`ink-2` **1,81** · `ink-2`→`ink-3` **1,89**. Parejos, que es la condición
para que la jerarquía se lea.

#### Lo que el monocromo obliga a aceptar

En una escala de grises las series de gráfico se acercan por fuerza: la distancia entre vecinas es
**2,22 · 1,92 · 1,52**, y `chart-4` roza el mínimo con **3,03:1** sobre blanco. Por eso
`ModelQuality` **no depende solo del tono**: el orden de las barras es el orden de AUPRC y cada
modelo lleva su cifra escrita. Cuatro series es el techo de este sistema; una quinta no sería
distinguible y `chart-5` se eliminó al pasar a monocromo.

#### La jerarquía sin acento

Con `accent == ink`, un botón primario y un enlace ya no se distinguen por color. La cargan otras
dos cosas:

- **Relleno y peso de borde.** `Button` primario va relleno; el secundario, con `border-line-strong`
  sólido; el fantasma, sin caja.
- **Peso y subrayado en vez de tono.** Los enlaces de texto se marcan con subrayado o con
  `font-semibold`, nunca con `text-accent` (que hoy sería idéntico al texto normal).

#### Los bordes de control llevaban alfa y no cumplían (corregido el 2026-08-31)

`line-strong` con opacidad —`border-line-strong/55` y `/60`— compone sobre blanco a rgb(183) y
rgb(177): **2,00:1 y 2,14:1**, por debajo del 3,0 que exige 1.4.11 para el límite de un control.
Afectaba a `Button` secundario, `Input`, el menú de cuenta, el chip de salud (que además usaba
`line-2`, **1,45:1**) y los controles de la encuesta. Peor aún, el `hover:border-ink/45` daba
**3,14:1**: el estado de foco era **más claro** que el de reposo.

Hoy todos usan `line-strong` **sólido** (4,12:1) y el hover salta a `ink`. Barrido en el DOM vivo de
las cinco rutas: **0 fallos en 101 controles**.

#### Dos tokens muertos

`ink-inv` y `ok-inv` nacieron para el `Toast` cuando pintaba sobre `bg-ink`. Al devolverlo a
superficie de tarjeta dejaron de usarse, y se eliminaron de `globals.css` el 2026-08-31 (`grep`
confirma cero referencias en `app/`, `components/` y `lib/`).

### 3.2 Tipografía

- **Schibsted Grotesk** (`--font-ui`) — títulos e interfaz.
- **JetBrains Mono** (`--font-data`) — **solo** cifras, códigos, identificadores y fechas.
- Cargadas con `next/font/google` en [`app/layout.tsx`](app/layout.tsx).
- `tabular-nums` global en `.font-mono` para que los números no bailen al actualizarse.

Escala de **seis pasos**, ni uno más (el diseño anterior tenía 19 tamaños distintos, cinco de ellos
con medio píxel):

```
text-2xs 11px · text-xs 12px · text-sm 13px · text-base 15px · text-lg 20px · text-xl 30px
```

### 3.3 Geometría, espaciado y elevación

Tres radios: `rounded-sm` 6px (chips, celdas) · `rounded-md` 8px (botones, campos) ·
`rounded-lg` 14px (paneles y tarjetas). Más `rounded-full` para insignias. Espaciado, el de
Tailwind (4 px).

Tres elevaciones, ya tokenizadas: `shadow-panel` (tarjeta) · `shadow-pop` (tooltip y aviso) ·
`shadow-modal` (diálogo). Eran los **únicos valores arbitrarios que quedaban en el proyecto** —
cinco componentes repetían la misma `rgba` a mano, y el velo del modal era un
`bg-[rgba(20,24,28,0.32)]` suelto que hoy es el token `overlay`.

### 3.4 Utilidades propias (`@layer utilities`)

- `.microlabel` — etiqueta en mayúsculas con tracking, 11px y color que sí cumple AA.
- `.reveal` / `.reveal-stagger` — entrada de contenido en CSS puro.

Desaparecieron `.grid-overlay`, `.scanlines`, `.footer-grid`, `.footer-sweep` y los keyframes
`led-pulse`, `grid-drift` y `footer-sweep`: eran cuatro utilidades y tres animaciones decorativas.

### 3.5 Foco y motion

- **Foco visible por defecto en todo lo interactivo**, con una sola regla `:focus-visible` en
  `globals.css`. Antes existía **un único** `focus-visible` en toda la aplicación.
- **`prefers-reduced-motion` cubre todo**: una guarda global en CSS más
  `<MotionConfig reducedMotion="user">` en la raíz ([`components/motion-provider.tsx`](components/motion-provider.tsx)).
  Antes la media query solo apagaba dos utilidades y cuatro de siete componentes de motion
  ignoraban la preferencia.

### 3.5b Convenio numérico

**Coma decimal y espacio de millar** en toda la consola —`259 940`, `9 000`, `22,7`, `0,485`—, el
mismo convenio que usa la tesis v3. El separador de grupo es un espacio de no separación (U+00A0),
así que una cifra nunca se parte entre dos líneas, y también se agrupan las de cuatro dígitos, que
`es-ES` deja sin agrupar por defecto. Lo fijan dos constantes (`LOCALE` y `GRUPO` en
`lib/utils.ts`) y lo aplican `formatNum()`, `formatRisk()` y `formatInt()`.

> Hasta el 2026-10-02 el millar se marcaba con punto (`259.940`) y las cifras de cuatro dígitos
> salían sin agrupar (`9000`); se cambió para que las capturas digan lo mismo que la tesis.
>
> Antes convivían dos convenios: `toLocaleString("es-PE")` daba `259,940` con **coma de millar**
> mientras los decimales salían de `toFixed()` como `22.7` con **punto**. En la misma pantalla la
> coma significaba dos cosas, y la AUPRC se leía `0.485` cuando la tesis la cita como `0,485`.
> Las coordenadas de los `path` SVG (`kpi-card`) **no** se localizan: romperían el dibujo.

### 3.6 Helpers

- [`lib/utils.ts`](lib/utils.ts) — `cn()`, `formatRisk()`, `formatInt()`, `plural()`, `countLabel()`.
- [`lib/decisions.ts`](lib/decisions.ts) — **fuente única** de cómo se nombra y colorea una decisión
  (`DECISION_LABEL`, `DECISION_TONE`, `DECISION_COLOR`, `DECISION_TEXT`). Antes el mismo trío se
  escribía de tres formas distintas en tres archivos.
- [`lib/reports-labels.ts`](lib/reports-labels.ts) — `ACTION_LABEL`, `STATUS_LABEL`, `STATUS_TONE`.

---

## 4. Primitivas de UI (`components/ui/`)

| Archivo | Qué es |
|---|---|
| [`card.tsx`](components/ui/card.tsx) | `Panel` — superficie blanca con filete y sombra mínima. |
| [`button.tsx`](components/ui/button.tsx) | `Button` + `buttonClasses()` — variantes `primary/secondary/ghost/danger`, tamaños `sm/md/icon`, y prop `loading` con giro y `aria-busy`. |
| [`input.tsx`](components/ui/input.tsx) | `Input` — borde `line-strong` sólido, icono opcional, props `invalid` (marca `aria-invalid`) y estilo propio de `disabled`. |
| [`tabs.tsx`](components/ui/tabs.tsx) | `Tabs` — patrón ARIA completo: `tabIndex` móvil, flechas, Inicio/Fin, `disabled`, y ranura `action` a la derecha. |
| [`badge.tsx`](components/ui/badge.tsx) | `Badge` — píldora con tono y punto opcional. |
| [`status-badge.tsx`](components/ui/status-badge.tsx) | `StatusBadge` — decisión del modelo; etiqueta y tono desde `lib/decisions`. |
| [`table.tsx`](components/ui/table.tsx) | `Table` / `Th` / `Td` / `RowButton` — la fila clicable es **alcanzable por teclado**. |
| [`skeleton.tsx`](components/ui/skeleton.tsx) | `Skeleton`, `PageHeaderSkeleton`, `SectionHeaderSkeleton`, `TabsSkeleton`, `TableSkeleton` — huecos dimensionados con las medidas reales (§13.3). |
| [`empty-state.tsx`](components/ui/empty-state.tsx) | `EmptyState` — qué falta y qué hacer; `role="status"` para que el filtro sin resultados se anuncie. |
| [`alert.tsx`](components/ui/alert.tsx) | `Alert` — error o aviso con `role="alert"`; acepta `id` para que un campo lo referencie con `aria-describedby`. |
| [`stat.tsx`](components/ui/stat.tsx) | `Stat`, `StatSkeleton` (104 px, el alto real) y `Field` (muestra «—» cuando el dato falta). |
| [`section-header.tsx`](components/ui/section-header.tsx) | `SectionHeader` — título + ayuda + ranura `action` al extremo derecho. |
| [`info-tip.tsx`](components/ui/info-tip.tsx) | `InfoTip` — portal `fixed`, Escape, y **cierre al desplazar**: la posición se fija una sola vez en coordenadas de viewport. |
| [`dialog.tsx`](components/ui/dialog.tsx) | `Dialog` — portal a `body`, focus trap, foco devuelto, Escape, y ranura `overlay` para tapar el diálogo entero durante una espera. |
| [`toast.tsx`](components/ui/toast.tsx) | `Toast` — aviso de acción hecha, con barra de plazo y «Deshacer». |
| [`counter.tsx`](components/ui/counter.tsx) | `Counter` — interpola desde el valor **anterior**, no desde cero. |
| [`reveal.tsx`](components/ui/reveal.tsx) | `Reveal` — CSS puro, sin `"use client"`. |
| [`logo.tsx`](components/ui/logo.tsx) | `Logo` / `LogoMark` — la marca de Atalaya: la «A» con la silueta encapuchada, trazada en SVG (47 puntos) desde la imagen original. Hereda `currentColor`, así que sirve blanca sobre el panel del login y negra en el rail. El favicon (`app/favicon.ico`, 16–256 px) es la misma marca en blanco sobre baldosa negra, para que se vea en pestañas claras y oscuras. |
| [`masked-id.tsx`](components/ui/masked-id.tsx) | `MaskedId` — seudónimo de cuenta con el tramo central difuminado. Difumina un relleno fijo, no el tramo real, que así nunca llega al DOM (§16.3). |
| [`user-avatar.tsx`](components/ui/user-avatar.tsx) | `UserAvatar` — `boring-avatars` variante `bauhaus` con paleta de solo oscuros (§13.4). |
| [`flag.tsx`](components/ui/flag.tsx) | `Flag` + `countryName` — bandera por ISO-2, servida como archivo estático. |
| [`local-time.tsx`](components/ui/local-time.tsx) | `LocalTime` — fecha en la zona del administrador dentro de un panel renderizado en servidor. |
| [`iridescence.tsx`](components/ui/iridescence.tsx) | Shader del login en WebGL puro, monocromo (§13.2). |
| [`loader-cubes.tsx`](components/ui/loader-cubes.tsx) | Cubos isométricos en Lottie, más `preloadCubes()` (§13.2). |
| [`loading-overlay.tsx`](components/ui/loading-overlay.tsx) | `LoadingOverlay` — espera a pantalla completa (`scope="screen"`) o dentro de un diálogo (`scope="container"`). |

## 5. Componentes del dashboard (`components/dashboard/`)

| Archivo | Qué es |
|---|---|
| [`shell.tsx`](components/dashboard/shell.tsx) | Cliente que envuelve el dashboard: estado colapsado del rail en `localStorage` y ancho por variable CSS `--rail`. |
| [`sidebar.tsx`](components/dashboard/sidebar.tsx) | `Sidebar` (marca, nav agrupada, `HealthChip` real, cuenta) y `MobileTabs`. |
| [`nav-link.tsx`](components/dashboard/nav-link.tsx) | `NavLink` en sus tres formas: rail expandido, rail colapsado con tooltip propio, y pestaña móvil. |
| [`use-nav-shortcuts.ts`](components/dashboard/use-nav-shortcuts.ts) | Atajos 1-5 **implementados de verdad**; no disparan al escribir ni con un diálogo abierto. |
| [`mobile-header.tsx`](components/dashboard/mobile-header.tsx) | Cabecera solo para pantallas pequeñas. |
| [`page-header.tsx`](components/dashboard/page-header.tsx) | `PageHeader` — título, resumen y acciones. |
| [`account-menu.tsx`](components/dashboard/account-menu.tsx) | Sesión: `aria-expanded`, Escape, foco devuelto. **Único** cierre de sesión. |
| [`about-dialog.tsx`](components/dashboard/about-dialog.tsx) | Ficha del sistema, dentro del menú de sesión. |
| [`summary-kpis.tsx`](components/dashboard/summary-kpis.tsx) | Los 4 indicadores del Resumen. **Server Component**: 3 salen de Postgres durante el render. |
| [`latency-kpi.tsx`](components/dashboard/latency-kpi.tsx) | El cuarto KPI, el único que se mide en el navegador (§7.2). |
| [`kpi-card.tsx`](components/dashboard/kpi-card.tsx) | `KpiCard` con sparkline SVG propia. |
| [`recent-access.tsx`](components/dashboard/recent-access.tsx) | **Accesos recientes** — consulta en servidor; trae además las fichas de esas cuentas. |
| [`recent-access-table.tsx`](components/dashboard/recent-access-table.tsx) | Su tabla interactiva: la fila abre la ficha del caso (§13.5). |
| [`recent-reports.tsx`](components/dashboard/recent-reports.tsx) | **Casos resueltos** — consulta en servidor. |
| [`recent-reports-table.tsx`](components/dashboard/recent-reports-table.tsx) | Su tabla interactiva: la fila abre el acta, en solo lectura. |
| [`scorer-test.tsx`](components/dashboard/scorer-test.tsx) | **Probar el scorer** — dos presets explicados en paralelo (`/score/explain`) sobre una misma escala, con las dos señales que más pesaron. |
| [`model-quality.tsx`](components/dashboard/model-quality.tsx) | Barras de AUPRC, una serie por modelo, más diálogo de detalle. |
| [`model-curves.tsx`](components/dashboard/model-curves.tsx) | Curvas PR y ROC. |
| [`confusion-matrix.tsx`](components/dashboard/confusion-matrix.tsx) | Matriz 2×2 normalizada **por fila**, con recall, precisión, FPR y umbral derivados. |
| [`drift-chart.tsx`](components/dashboard/drift-chart.tsx) | Serie estático vs. adaptativo con líneas de drift y reentreno. |
| [`adaptive-panel.tsx`](components/dashboard/adaptive-panel.tsx) | Estado del loop adaptativo en runtime (`/adaptive/status`) y escenario con drift natural (`POST /adaptive/scenario`, §17). |
| [`risk-bar.tsx`](components/dashboard/risk-bar.tsx) | Índice 0-100 con zonas en una leyenda de una línea; **umbrales desde `/health`**. Con `meaning`, dice qué fracción de su banda eran ataques en el test (`/metrics/risk-index`). |
| [`shap-explanation.tsx`](components/dashboard/shap-explanation.tsx) | Dos columnas, «bajan» / «suben»; país y red con su nombre, su cuota de tráfico y su tasa histórica de ataque. Exporta `signalLabel`, `relevantSignals` y `caseReason`, que usan la decisión, el acta y la cola de reportes. |
| [`user-profile.tsx`](components/dashboard/user-profile.tsx) | `UserProfileView` — la evidencia de la cuenta. |
| [`user-case-dialog.tsx`](components/dashboard/user-case-dialog.tsx) | Orquesta las dos superficies del caso: ficha ↔ decisión (§11). |
| [`case-action-bar.tsx`](components/dashboard/case-action-bar.tsx) | Barra fija al pie de la ficha; pasa a estado resuelto en 160 ms. |
| [`case-actions.ts`](components/dashboard/case-actions.ts) | La escala de severidad: fuente única del orden y del impacto de cada acción. |
| [`decision-dialog.tsx`](components/dashboard/decision-dialog.tsx) | Diálogo de decisión; **reemplaza** a la ficha, no se apila encima. |
| [`use-case-report.ts`](components/dashboard/use-case-report.ts) | Estado del caso, compartido por las dos superficies. Sustituye a `state-machine.tsx`. |
| [`report-record.tsx`](components/dashboard/report-record.tsx) | `ReportRecord` — el reporte como acta. Sin `onResolve` queda de solo lectura. |

## 6. Páginas

### `/login` — [`app/login/page.tsx`](app/login/page.tsx)
Pantalla partida: shader monocromo a la izquierda con la marca y tres cifras reales de la tesis
(constante `FACTS` — **si cambian en la evidencia hay que cambiarlas ahí**), formulario a la derecha.
En móvil el panel se reduce a una franja de 160 px: manda el formulario. Avisa cuando la sesión
caducó (`?expired=1`, que pone `lib/api` al recibir un 401), y el error marca además los dos campos
con `aria-invalid` y los apunta al `Alert` por `aria-describedby`.

El envío tiene **dos fases declaradas**, `auth` y `nav`, y muestra el cargador de cubos en ambas
(§13.2). El estado no se limpia al navegar: hacerlo en un `finally` devolvía el botón a «Entrar»
mientras la ruta seguía resolviéndose, y ese hueco mudo era lo que parecía que el login se colgaba.

### `/dashboard` — Resumen — [`app/dashboard/page.tsx`](app/dashboard/page.tsx)
Cuatro KPI reales · **Accesos recientes** · **Calidad de los modelos** junto a **Probar el scorer** ·
**Casos resueltos**. Las filas de los dos paneles con tabla **abren su diálogo** (§13.5), y cada
cabecera lleva su enlace a la vista completa como botón, no como texto subrayado.

### `/dashboard/users` — Usuarios — [`app/dashboard/users/page.tsx`](app/dashboard/users/page.tsx)
Tabla full-width con buscador (debounce 300 ms), filtro por banda de riesgo y scroll infinito sobre
`GET /api/users`. Las filas son `RowButton`: se abren con ratón **y con teclado**. Al activarlas se
abre la ficha completa (`UserProfileView`).

### `/dashboard/reports` — Reportes — [`app/dashboard/reports/page.tsx`](app/dashboard/reports/page.tsx)
Cola real desde `GET /api/reports`, con filtro por estado y contadores. Los filtros solo ofrecen
estados que existen: antes la cabecera contaba los «Abierto» pero ninguna pestaña podía aislarlos.
Una sola implementación de la fila (la tabla scrollea en horizontal en móvil) en lugar de las cuatro
que había.

### `/dashboard/drift` — Concept drift — [`app/dashboard/drift/page.tsx`](app/dashboard/drift/page.tsx)
Experimento F4: KPIs, `DriftChart` y el panel de adaptación en runtime, con el escenario de drift
natural del RBA (§17).

### `/dashboard/survey` — Encuesta — [`app/dashboard/survey/page.tsx`](app/dashboard/survey/page.tsx)
Cuestionario del Anexo 2 (19 ítems Likert + 3 abiertas) e indicadores ISA y alfa de Cronbach.
**Los resultados agregados van debajo del formulario**: mostrarlos encima sesgaba al encuestado con
la media de los demás antes de que respondiera. Con la primera respuesta real, el panel del piloto
simulado se oculta; el identificador sugiere `P-01`, un formato correlativo como el que se
usó al transcribir la aplicación real (`research/docs/metodologia-datos.md` §4). La página la presenta como
confidencial y de análisis agregado. `POST /api/survey` rechaza con 409 un identificador que
ya respondió: un repetido contaría dos veces a una persona en el ISA y el alfa.

### Shell — [`app/dashboard/layout.tsx`](app/dashboard/layout.tsx)
Rejilla `var(--rail) | 1fr`, donde `--rail` vale 236 px o 60 px según el estado del sidebar, que
gobierna [`shell.tsx`](components/dashboard/shell.tsx) y persiste en `localStorage`. **No hay barra
superior en escritorio**: el `h1` de cada página dice dónde estás y el sidebar lo marca; el
breadcrumb anterior era una tercera copia, y lo acompañaban un reloj decorativo y un LED que nunca
cambiaba de estado.

### Huecos de ruta — `loading.tsx`
`/dashboard`, `/dashboard/users` y `/dashboard/reports` tienen su `loading.tsx`, y **cada `page.tsx`
lo reutiliza como `fallback` de su `<Suspense>`**: una sola definición, para que la espera de la ruta
y la de los datos no puedan dibujar formas distintas. El porqué y las medidas, en §13.3.

---

## 7. Conexiones con el backend (no romper)

El cliente vive en [`lib/api.ts`](lib/api.ts). **FastAPI** (base `NEXT_PUBLIC_API_URL`) sirve
inferencia, métricas y el loop adaptativo; los **datos operacionales** los sirve el propio Next.js
desde Postgres vía Prisma.

| Endpoint | Origen | Lo consume |
|---|---|---|
| `POST /score` | FastAPI | — (la consola explica siempre; `/score` queda para la plataforma) |
| `POST /score/explain` | FastAPI | `ScorerTest`; `UserProfileView` solo si la cuenta no trae SHAP precalculado |
| `GET /metrics/risk-index` | FastAPI | `useRiskIndex()` → `RiskBar` (significado de la banda) y `ShapExplanation` (tasa media) |
| `POST /auth/login` | FastAPI | `/login` |
| `POST /feedback` | FastAPI | `useCaseReport().resolve()` (best-effort), con `case_id` = `userId` (§18) |
| `GET /health` | FastAPI | `HealthChip` del sidebar y `useThresholds` |
| `GET /adaptive/status` | FastAPI | `AdaptivePanel` |
| `POST /adaptive/scenario` | FastAPI | `AdaptivePanel` → botón «Ejecutar escenario» (§17), con la política de etiquetas del selector (§18) |
| `GET /metrics/drift` | FastAPI | `DriftChart` |
| `GET /metrics/models` | FastAPI | `ModelQuality` |
| `GET /api/events` | **Next + Prisma** | `RecentAccess` |
| `GET /api/users` · `/api/users/{id}` | **Next + Prisma** | `/dashboard/users`; `{id}` solo como respaldo (§13.5) |
| `GET/POST /api/reports` · `PATCH /api/reports/{id}` | **Next + Prisma** | `/dashboard/reports`, `useCaseReport` |
| `GET/POST /api/survey` | **Next + Prisma** | `/dashboard/survey` (reales y piloto simulado, aparte) |
| `POST/DELETE /api/session` | **Next** | login y cierre de sesión: cookie httpOnly que valida `middleware.ts` |

### 7.2 La latencia P95 depende de una cabecera expuesta

El KPI de latencia no lo calcula el frontend a ojo: lee el header **`X-Response-Time`** que pone el
middleware de FastAPI en cada respuesta. Por defecto el navegador **no** deja que JavaScript vea esa
cabecera en una petición cross-origin: `fetch().headers` solo expone la lista segura
(`content-type`, `content-length`, …). El KPI se quedaba en «midiendo… 0/5» para siempre.

Lo habilita `expose_headers=["X-Response-Time"]` en el `CORSMiddleware` de
`backend/app/main.py`. **Es un contrato entre los dos módulos**: si alguien limpia esa lista, el KPI
deja de medir sin que nada falle ni aparezca un error. Verificado en el navegador el 2026-08-31 —
la cabecera pasó de `null` a `1.5ms`.

**Capa de datos (Prisma).** [`prisma/schema.prisma`](prisma/schema.prisma): `User`, `LoginEvent`,
`Report`, `SurveyResponse`. Clientes y serializadores en [`lib/prisma.ts`](lib/prisma.ts),
[`lib/users.ts`](lib/users.ts), [`lib/events.ts`](lib/events.ts), [`lib/reports.ts`](lib/reports.ts)
y [`lib/survey.ts`](lib/survey.ts).

Auth: el JWT viaja a FastAPI desde `localStorage` y, en una cookie httpOnly, protege las rutas de
Next: [`middleware.ts`](middleware.ts) lo valida (HS256 con `SECRET_KEY`, `exp` vigente) antes de
servir `/dashboard/*` y `/api/*` ([`lib/auth.ts`](lib/auth.ts), §16.4).

### 7.1 `LoginEvent`: los accesos reales

`User.recent` (JSONB) guarda los últimos ~6 accesos de cada cuenta. Para poder **ordenarlos por
fecha sobre todo el conjunto** se materializan en la tabla `login_events`, con índice descendente
por `time`. Sin ella, cada consulta escanearía las 50 000 filas de `users` —arrastrando su columna
`shap` desde TOAST— y expandiría ~300 000 elementos JSON.

La tabla se rellena con un `INSERT … SELECT … jsonb_array_elements` en la migración
`20260830120000_add_login_events` y, tras cada `pnpm db:seed`, en el propio seed (la FK tiene
`ON DELETE CASCADE`, así que el `deleteMany` de usuarios la vacía). **No re-puntúa nada**: copia el
riesgo que el modelo servido ya calculó al exportar, y **conserva la marca de tiempo original del
RBA**. La consola muestra esa fecha tal cual y declara el rango en el pie del panel, leído de la
propia tabla — no escrito a mano.

**Verificado contra la base real (2026-08-30):** 209 959 filas sobre 50 000 cuentas, exactamente el
número de elementos del JSONB (el filtro por patrón ISO no descartó ninguno). Rango real del export
servido: **2020-02-03 a 2020-03-07**. La consulta del panel resuelve en **0,34 ms** con
`Index Scan using login_events_time_idx`. `prisma migrate diff` no detecta deriva entre el esquema
y la migración escrita a mano.

---

## 8. Datos reales vs. simulados

**No queda nada mock.** Y lo que es una simulación lo dice:

| Superficie | Origen |
|---|---|
| 4 KPI del Resumen | Agregados de Postgres + P95 medido del header `X-Response-Time` |
| Accesos recientes | `login_events` (RBA real, puntuado por el modelo servido) |
| Usuarios, Reportes, Encuesta | Postgres |
| Calidad de modelos, Concept drift, Adaptación | FastAPI |
| **Probar el scorer** | **Evento de ejemplo elegido por el administrador** → `POST /score` real. Declarado como prueba manual en su tooltip. |

Tres cosas que el diseño anterior afirmaba y no eran ciertas, ya corregidas:

1. **«Monitoreo en vivo»** llamaba a `POST /score` con eventos que el navegador inventaba con
   `Math.random()` cada 1,9 s, y los presentaba como observación. Sustituido por accesos reales.
2. **La latencia P95 del sidebar** estaba escrita a mano (`19 ms (ref. carga)`), una cifra que
   `00-PROYECTO.md` §3 marca como superada. Ahora sale de la misma medición que el KPI.
3. **El LED del topbar y la píldora «En vivo»** seguían en verde con el backend caído. Eliminados;
   el estado real vive en el `HealthChip` del sidebar, que sí conmuta a «Sin conexión».

---

## 9. Decisiones y arreglos notables del refactor

- **Una sola librería de motion.** GSAP y `@gsap/react` se desinstalaron: cubrían tres fades y un
  contador que ahora hacen CSS y `requestAnimationFrame`. `motion` se queda para diálogos, barras
  SHAP y el check de éxito.
- **Se eliminaron los retardos fabricados.** `user-profile` esperaba 1 200 ms «para mantener la
  sensación» de que el modelo pensaba —sobre datos que ya estaban en memoria— y otros 1 500 ms en el
  camino en vivo. Si el SHAP viene precalculado con el perfil, ahora se muestra directamente, sin
  botón y sin espera.
- **El contador dejó de reiniciarse desde cero.** Declaraba `{ n: 0 }` dentro del efecto con
  `[value]` como dependencia: la latencia P95, que se refresca cada 2 s, caía a 0 y volvía a subir
  mostrando números que nunca se midieron. Ahora interpola desde el valor anterior.
- **Los umbrales de decisión salen de `/health`.** `RiskBar` los tenía como constantes 40/70, así
  que podía contradecir a la decisión que estaba explicando.
- **KPI sin dato muestran «—», no 0.** `summary-kpis` colapsaba el nulo con `?? 0` antes de
  comprobarlo, así que sin base de datos pintaba «0.0» como si fuera una medición de riesgo cero.
- **Un solo cierre de sesión.** Había dos en el mismo viewport y limpiaban cosas distintas: el del
  sidebar dejaba el usuario en `localStorage`, así que el login siguiente te saludaba con la sesión
  que acababas de cerrar.
- **Código muerto eliminado:** `live-scorer` (no lo importaba nadie) se recuperó como `scorer-test`;
  `risk-meter` (solo lo usaba `live-scorer`, y solapaba con `RiskBar`), `led`, `logout-button`,
  `live-stream` y `topbar` se borraron.
- **Texto recortado.** Fuera las píldoras de sección inventadas («Gestión», «Cola», «En vivo»,
  «F4 · Experimento»), los subtítulos que explicaban el motor de base de datos al administrador, las
  instrucciones obvias («haz click para ver»), el ensayo sobre AUPRC dentro de una tarjeta y los dos
  diccionarios de métricas que decían lo mismo con palabras distintas.
- **El login dice por qué falló.** `login()` lanzaba el texto fijo «Credenciales inválidas» ante
  *cualquier* respuesta no-OK, así que con el backend caído acusaba al administrador de escribir mal una
  contraseña correcta. Pasó en una sustentación real, con el token caducado a los 60 min. Hoy
  distingue tres casos —red inalcanzable, error del servidor con su código HTTP, y credenciales
  realmente incorrectas— y el backend da 8 h de token (`ACCESS_TOKEN_EXPIRE_MINUTES`).
- **Aprendizajes portables que sobreviven** (no re-aprenderlos): tooltips y diálogos en portal a
  `document.body` con `position: fixed`, porque cualquier ancestro con `transform` rompe `fixed` y
  los contenedores con `overflow` recortan; `AnimatePresence mode="wait"` con hijos no-motion
  bloquea el montaje del siguiente estado; no animar `x` en contenedores con hijos `absolute`;
  `overflow-anchor: none` en feeds que descartan filas.

---

## 10. Cómo correrlo

```bash
cd frontend
pnpm install
pnpm exec prisma migrate deploy   # crea login_events y la rellena desde users.recent
pnpm db:seed                      # solo si hay que resembrar
pnpm dev                          # http://localhost:3000 (analyst / atalaya-demo)
```

Requiere Postgres (`docker compose up -d db`) y, para métricas y scoring, FastAPI en
`localhost:8000`. `pnpm dev` avisa al arrancar si Postgres no responde. `frontend/.env.local` necesita
`SECRET_KEY`, la misma del `.env` de la raíz: sin ella el middleware devuelve siempre al login.

> **Ojo:** `pnpm build` sobrescribe el `.next` del `pnpm dev` en marcha y lo deja con
> `Internal Server Error`. Si pasa, reinicia el dev server; no es un fallo del código.

Verificación antes de dar nada por hecho: `pnpm typecheck` · `pnpm lint` · `pnpm build`.

---

## 11. Escala de superficies (regla que gobierna todo el contraste)

Tres planos, y cada elemento vive en exactamente uno:

| Plano | Token | Dónde |
|---|---|---|
| Página | `canvas` `#f4f4f4` | fondo del shell **y cuerpo de los diálogos** |
| Tarjeta | `surface` `#ffffff` | `Panel`, `Stat`, `Field` — todo lo que flota sobre el lienzo |
| Hundido | `surface-2` `#ececec` | lo anidado **dentro** de una tarjeta blanca: hovers, franjas, chips |

> **`surface-2` valía `#f7f9fb` = 1,055:1 sobre blanco.** Era invisible, y por eso toda caja
> anidada —métricas, rieles de barra, tarjetas de acción, esqueletos— se leía como una lámina
> plana. Hoy vale `#ececec` (**1,18:1** sobre blanco). Es el arreglo de fondo de «el contraste se ve
> raro».

**Un plano solo funciona dentro del que le toca.** `surface-2` sobre `canvas` da **1,07:1** —
prácticamente el mismo gris. No es un defecto: `surface-2` está definido para vivir *dentro* de una
tarjeta blanca, y ahí da 1,18. Poner una caja hundida directamente sobre el lienzo la hace
desaparecer.

Dos corolarios que se comprobaron en el DOM vivo, no en el CSS:

- **El cuerpo del diálogo es `canvas`, no `surface`.** Al blanquearlo, los `Panel` de dentro
  quedaban blanco sobre blanco. El modal replica la jerarquía de la página.
- **`line` separa, `line-strong` identifica.** Un control delimitado con `border-line` da 1,30:1 y
  no cumple 1.4.11. Hoy `Button` secundario, `Input`, el menú de cuenta y el chip de salud usan
  `border-line-strong` **sólido** (4,12:1). El alfa que tuvieron durante un día lo bajaba a 2,0-2,1
  y volvía a incumplir: ver §3.1.

Tokens de apoyo: `chart-grid` `#cfcfcf` (rieles y rejilla de gráfico; sobrevive al hover) y
`skeleton` `#dcdcdc` (el hueco de carga tiene que leerse como vacío sobre una tarjeta blanca:
1,37:1).

### Las tres piezas elegidas (2026-08-30)

Se descartaron sus versiones anteriores tras un artefacto de selección con tres alternativas cada
una. Aron eligió **A3 · B1 · C1**:

- **`scorer-test.tsx` — comparador.** Sin pestañas: puntúa los dos presets en paralelo y los
  enseña lado a lado sobre **una misma escala** con los dos marcadores. Lo interesante del panel
  es el contraste entre un acceso normal y uno sospechoso, y las pestañas lo escondían. Cada
  columna combina los rasgos del escenario con los `reasons` reales que devuelve el modelo.
- **`shap-explanation.tsx` — dos columnas.** «Bajan el riesgo» / «Suben el riesgo», cada una
  ordenada por peso y con barras en **una sola dirección**. Las barras divergentes con eje central
  obligaban a comparar longitudes cruzando una línea. Las contribuciones por debajo de
  `NEGLIGIBLE = 0,05` se agrupan en una frase al pie en vez de gastar una fila cada una.
- **`confusion-matrix.tsx` — cuadrícula.** Componente nuevo, extraído de `model-curves`. Matriz
  2×2 real con los porcentajes **normalizados por fila**, más recall, precisión, FPR y umbral
  derivados. La versión anterior los sacaba sobre el total («falsos positivos 14,94 %»), que no
  responde a ninguna pregunta: la cifra útil es qué fracción de los legítimos recibe fricción.

### El caso de una cuenta: dos superficies, nunca apiladas (2026-08-30)

El diálogo de análisis se partió en dos, orquestadas por
[`user-case-dialog.tsx`](components/dashboard/user-case-dialog.tsx):

1. **La ficha** — evidencia desplazable con una **barra de acción fija** al pie
   ([`case-action-bar.tsx`](components/dashboard/case-action-bar.tsx)). Antes la decisión era la
   mitad derecha de la última fila, con el mismo peso visual que una lista de tres accesos.
2. **El diálogo de decisión** ([`decision-dialog.tsx`](components/dashboard/decision-dialog.tsx))
   — **reemplaza** a la ficha, no se apila encima. Presenta las cuatro acciones como una
   **escala de severidad** de menor a mayor consecuencia para el titular
   ([`case-actions.ts`](components/dashboard/case-actions.ts)); el orden y los tramos encendidos
   son información, no adorno.

**Navegación** (decisión de Aron): el fondo, `Escape` y un botón **«← Volver a la ficha» visible**
restauran la ficha; la **✕** cierra toda la pila. El botón existe porque separar «fondo = volver»
de «✕ = cerrar todo» rompe la convención y nadie lo descubriría probando.

El estado del caso vive en [`use-case-report.ts`](components/dashboard/use-case-report.ts), que
comparten las dos superficies. Sustituye a `state-machine.tsx` (eliminado).

**Al resolver se cierran las dos superficies** y se vuelve a la lista, con un
[`Toast`](components/ui/toast.tsx) que dice la acción, el código del reporte, si el caso alimentó
el loop adaptativo y un **Deshacer**. No es redundante con la barra en línea: el aviso cubre el
*momento* de la acción y la barra el *estado* del caso al reabrir la ficha. Y hace falta porque la
regla de triage de `GET /api/users` oculta las cuentas con caso resuelto: sin el aviso, la única
señal sería que la fila desaparece, lo que parece un fallo. La lista se refresca al resolver — antes
solo lo hacía al cambiar filtro o búsqueda, así que la cuenta resuelta seguía visible.

> El `Toast` no usa `AnimatePresence`: entra con una animación CSS y desaparece al desmontarse. Si
> el desmontaje dependiera de una animación de salida, bastaría con que el navegador pausara el
> `requestAnimationFrame` (pestaña en segundo plano) para dejar el aviso clavado en pantalla.

**Confirmación en línea.** `success-check.tsx` se eliminó: su secuencia duraba **850 ms** (anillo
de 600 ms más un trazo que arrancaba a los 500) y se mostraba en un segundo diálogo encima del
primero. Ahora la propia barra de acción pasa a estado resuelto en **160 ms** (`.reveal-fast`), con
el código del reporte, **si el caso alimentó el loop adaptativo** y un **Deshacer**.

> **Bug del `Dialog` que esto destapó.** `AnimatePresence` envolvía un **array** de dos hermanos
> (backdrop y panel). Cada salida se resuelve por separado y basta con que una no termine para que
> el diálogo se quede montado e invisible por encima del siguiente: al abrir la decisión quedaban
> dos `[role="dialog"]` en el DOM. Hoy es **una sola capa animada** con el backdrop dentro.

> **Parpadeo al abrir y cerrar (2026-09-24).** `motion` 11.18 anima la opacidad con WAAPI y
> retiraba la animación un fotograma antes de escribir el valor final: al abrir, el diálogo se
> apagaba un fotograma (0,99 → 0 → 1); al cerrar, destellaba a opacidad completa antes de
> desmontarse. Afectaba a todos los diálogos. Medido fotograma a fotograma en Chromium headless;
> `motion` 13.4.2 escribe el valor en el mismo fotograma. Se instaló la 13.4.2 y no la 13.4.3
> porque pnpm 11 exige un día de antigüedad (`minimumReleaseAge`) y no se le añadió excepción.
> Queda un coste aparte en el de XGBoost: Recharts bloquea 85–140 ms al abrir (producción) y el
> fundido se salta su primera mitad, sin parpadear.

### Login y navegación (2026-08-31)

**Login** — pantalla partida: panel animado a la izquierda, formulario a la derecha. El fondo es
[`ui/iridescence.tsx`](components/ui/iridescence.tsx): el shader *Iridescence* de ReactBits en
**WebGL puro**, sin `ogl` ni `three`. Esas librerías pesan 11 KB y ~170 KB gzip; aquí son ~70
líneas y **0 KB** — el bundle compartido sigue en 102 KB y el shader solo entra en `/login`.
Teñido monocromo (`MONO_TINT` `[0.46, 0.46, 0.48]`, colapsado a luminancia en el shader): el blanco
original da un arcoíris que no es de este producto. El panel lleva tres cifras reales de la tesis; **si cambian en la evidencia hay que
cambiarlas ahí** (constante `FACTS`).

Lleva: reserva en degradado CSS si no hay WebGL o se pierde el contexto (el lienzo perdido se
retira: Chrome lo pinta blanco y tapaba el degradado), parada del
`requestAnimationFrame` con la pestaña oculta, DPR acotado a 2 y un fotograma único con
`prefers-reduced-motion`. El tamaño del lienzo se corrige con `ResizeObserver` **y** con `resize`
de window: el observer se entrega dentro del ciclo de fotogramas, así que por sí solo no basta
cuando el navegador lo tiene pausado.

**Un lienzo por ejecución del efecto (2026-09-24).** La limpieza libera la GPU con `loseContext()`,
y React reusaba el mismo `<canvas>` al volver a ejecutar el efecto (StrictMode en dev, al volver al
login tras cerrar sesión): el segundo `getContext` devolvía el contexto ya perdido y el panel quedaba
en blanco. Ahora el efecto crea, añade y retira su propio lienzo; React nunca reutiliza ese nodo.

**Sidebar** — rail colapsable de 236 ↔ 60 px, con la preferencia en `localStorage`. El ancho vive
en la variable CSS `--rail` que fija [`shell.tsx`](components/dashboard/shell.tsx), el nuevo
cliente que envuelve el dashboard. Colapsado, cada enlace conserva su nombre accesible y muestra
un tooltip propio (`title` tarda demasiado en aparecer), y el item activo mantiene una barra de
acento, porque el fondo solo no lo distingue de un hover.

- **El estado del servicio pasa a un chip de una línea** (`HealthChip`) con punto de color y
  detalle desplegable — modelo, P95 y umbrales. Antes era una tabla mono de tres filas anclada al
  fondo del rail, con la versión del modelo cortada.
- **Avatar generado** con `boring-avatars` en [`ui/user-avatar.tsx`](components/ui/user-avatar.tsx),
  determinista por nombre. La variante y la paleta cambiaron el 2026-08-31 por un fallo de contraste
  real: ver §13.4.
- **Móvil**: barra inferior de pestañas con las cinco rutas (`MobileTabs`), y el chip de estado en
  la cabecera. Sustituye a `MobileNav`, que era una fila de píldoras con scroll horizontal, y cubre
  el hueco de que el estado y la cuenta no existían por debajo de `lg`.

> **Los errores de servidor ya no vuelcan su traza en pantalla.** Los componentes de servidor que
> llaman a Prisma pintaban `err.message`, y el mensaje de Prisma trae el code frame entero del
> chunk compilado: con Postgres caído, la consola mostraba un muro de `__TURBOPACK__imported__…`.
> El detalle va al log del servidor y la interfaz dice qué pasó y qué hacer.

### Tabs (`components/ui/tabs.tsx`)

Sustituyen a las filas de chips sueltos de Usuarios y Reportes, que ocupaban
un tercio del ancho y dejaban el resto vacío. La línea inferior recorre todo el contenedor, así
que la fila se lee como una división de la página; el slot `action` recibe lo que antes flotaba
sin sitio (el buscador, el botón «Actualizar», la leyenda del gráfico).

> **Sin `overflow` en la lista de pestañas.** `overflow-x` obliga a `overflow-y` a calcularse como
> `auto`, y el `-mb-px` del subrayado sobresale 1 px: eso pintaba una barra de scroll vertical
> fantasma en cada fila. Se reparte con `flex-wrap`.

## 12. Rendimiento — dónde estaba el tiempo (2026-08-31)

El síntoma era «doy click y tarda tres segundos, aunque haya esqueletos». Medido con el backend y
Postgres arriba, el reparto no era el que parecía:

| Ruta | Prisma real | HTTP en dev | Overhead de Next |
|---|---|---|---|
| `/api/users` (30 filas) | 42 ms | 420 ms | 378 ms |
| `/api/events` (8 filas) | 23 ms | 355 ms | 332 ms |
| `/api/reports` | 8 ms | 345 ms | 337 ms |

**Postgres hacía su parte en 8-42 ms.** El tiempo estaba en el frontend, en cinco sitios:

### 12.1 Nada se pedía hasta después de hidratar

34 de 51 `.tsx` eran `"use client"`, ninguna página consultaba en servidor y no había un solo
`loading.tsx` ni un `<Suspense>`. La cadena obligada era: click → RSC → descargar chunks → parsear →
hidratar → `useEffect` → `fetch` → pintar. **El esqueleto aparecía antes de que el dato se hubiera
pedido siquiera**, que es exactamente lo que se sentía.

Hoy el Resumen, Usuarios y Reportes leen Postgres **durante el render** y cada panel transmite por su
cuenta dentro de un `<Suspense>`. Los `loading.tsx` —la frontera que Next pinta al instante, sin
esperar al servidor— llegaron después, en la tanda de §13.3. La consulta comparte código con el Route Handler
([`lib/users.ts`](lib/users.ts), [`lib/events.ts`](lib/events.ts), [`lib/reports.ts`](lib/reports.ts))
para que las dos entradas filtren y ordenen igual. Las listas siguen siendo cliente —la búsqueda con
debounce, el filtro y el scroll infinito lo exigen— pero arrancan con la primera página ya servida.

> **Trampa que costó un bug:** `page.tsx` importaba `PAGE_SIZE` de un módulo `"use client"`. Next
> sustituye ese módulo por una **referencia de cliente**, así que la constante llegaba como objeto,
> `Math.floor()` daba `NaN` y Prisma se quedaba sin `take`. El tamaño de página viaja por prop.

### 12.2 El barril de banderas: 1 MB de JS

`import * as Flags from "country-flag-icons/react/3x2"` con acceso `Flags[code]`. El país sale de la
base de datos **en tiempo de ejecución**, así que ningún bundler puede sacudir el barril y entraban
las **265** banderas: 1 039 730 bytes medidos en el chunk, para pintar ocho.

Hoy se sirven como archivos desde `public/flags/`, que **genera
[`scripts/copy-flags.mjs`](scripts/copy-flags.mjs)** en `predev` y `prebuild` (está en `.gitignore`:
la librería sigue siendo la única fuente y el repositorio no carga con 265 archivos). El navegador
baja solo las que ve —146 B a 5,3 KB— y las cachea; en JS quedan los 1 844 bytes de `hasFlag`.

Medido con un A/B de build, todo lo demás idéntico:

| Ruta | Con el barril | Con archivos |
|---|---|---|
| `/dashboard` | 325 kB | **270 kB** |
| `/dashboard/users` | 219 kB | **165 kB** |
| `/dashboard/reports` | 212 kB | **158 kB** |

*(First Load JS comprimido.)* **No hay una librería de iconos que evite esto**: Phosphor tiene 1 512
iconos y ninguna bandera de país; los emoji `🇵🇪` no tienen glifo en Windows y se pintan como dos
letras; `flag-icons` es literalmente esta misma solución en otro paquete; `react-country-flag` en
modo SVG depende de un CDN externo. Comprobado, no supuesto.

### 12.3 Seis componentes pedían `/health` por separado

`useThresholds()` lo usan seis componentes y cada uno disparaba su propio `getHealth()`: cuatro
`/health` por navegación al Resumen. Hoy `getHealthShared()` comparte una promesa en vuelo con
caducidad de 10 s. `getHealth()` sigue yendo a la red siempre, porque el sondeo del `HealthChip`
tiene que poder detectar que el backend se cayó.

### 12.4 Agregados de tabla entera en cada petición

`users.aggregate` barría las 50 000 filas (seq scan de un heap de 154 MB) **en cada página del scroll
infinito**, y `login_events.aggregate` las 209 959 en cada refresco de un panel de ocho filas. Los dos
salen de datos que solo cambian al resembrar, así que [`lib/cache.ts`](lib/cache.ts) los memoiza 60 s
guardando **la promesa**, no el valor: eso fusiona además las llamadas simultáneas. Los contadores de
reportes **no** se memoizan — cambian en cuanto el administrador resuelve un caso.

### 12.5 Recharts 2 arrastraba lodash

La página de drift descargaba recharts 142 KB + lodash 33 KB. Recharts 3 cambió `lodash` por
`es-toolkit`; `pnpm why lodash` ya no devuelve nada. Migración: solo dos `formatter` de
`model-curves` necesitaron aflojar el tipo.

`optimizePackageImports: ["@phosphor-icons/react"]` en `next.config.mjs` porque Phosphor **no está**
en la lista por defecto de Next (verificable en `node_modules/next/dist/server/config.js`).

### 12.6 Resultado

| | Antes | Ahora |
|---|---|---|
| Peticiones al abrir el Resumen (dev) | **19** | **8** |
| `/health` por navegación | 4 | **1** |
| `/api/*` en el Resumen | 6 | **0** (viajan en el RSC) |
| Click → tabla, dev · mediana | Resumen 820 ms · Usuarios 1 176 ms | Resumen ~500 ms · Usuarios ~410-1 000 ms |
| Click → tabla, **producción** | — | **328-394 ms** |
| Páginas servidas con el dato dentro (prod) | — | 24-57 ms |

En dev la mejora es real pero moderada: la recompilación de Turbopack y el doble render de StrictMode
dominan el reloj. **El salto grande está en producción**, que es lo que corre el Docker y lo que se
enseña en la sustentación.

## 13. Monocromo, cargador y huecos de carga (2026-08-31, tarde)

Cuatro peticiones de Aron en la misma sesión: tokens en blanco y negro, rediseño de todas las
primitivas, su logo nuevo, y un cargador Lottie reutilizable. Lo que sigue es lo que costó de verdad.

### 13.1 El paso a monocromo

El acento pasó de `#2C4A7C` a la tinta. Antes de escribir un solo token se comprobó que la escala
aguantaba: los tres pasos de tinta, el borde de control sobre los cuatro planos y las cuatro series.
La tabla resultante está en §3.1; lo que **no** sobrevivió al cambio:

- **`chart-5` desaparece.** Cinco grises distinguibles no existen (§3.1).
- **`text-accent` deja de significar nada**, porque es el color del texto normal. Los enlaces pasan
  a subrayado o a peso.
- **Los bordes con alfa dejan de cumplir 1.4.11** y pasan a `line-strong` sólido.
- **`ink-inv` y `ok-inv` quedan muertos** y se borran.

Restos del sistema azul que seguían en `globals.css` y se limpiaron en la misma pasada: un
`--color-overlay` **duplicado** (ganaba el azul), las tres sombras teñidas de azul y el pulgar de la
barra de scroll con dos hex azul-grisáceos escritos a mano.

**Verificación:** barrido de contraste sobre el DOM vivo de las cinco rutas —no sobre el CSS—
midiendo cada texto contra su fondo efectivo y cada borde de control contra el suyo.
**0 fallos de texto** (210 textos en Usuarios, 177 en Encuesta, 83 en Concept drift) y **0 fallos de
borde en 101 controles**.

### 13.2 El cargador de cubos

El `.lottie` que trajo Aron es un ZIP con cuatro precomposiciones vectoriales, **sin imágenes ni
expresiones**, y su paleta es **solo `#000000` y `#ffffff`**: encaja con los tokens sin retocar nada.
Pesa **4,4 KB en gzip** (211 KB en crudo), y vive en `public/lottie/cubes-loader.json`.

- **Reproductor `lottie_light`** (45,7 KB gz frente a 75 del completo). Se puede usar el ligero
  precisamente porque la animación no lleva expresiones, que es lo único que ese build recorta.
- **Se carga con `import()` dinámico y se precarga al montar el login**, no al pulsar. Un cargador
  que aparece tarde no tapa la espera: la subraya. El build confirma que queda en su propio chunk y
  que `/login` sigue en 116 kB.
- **`viewBoxSize: "60 60 136 136"`.** Medido sobre los 216 fotogramas, el dibujo nunca sale de un
  cuadro de 124,7 × 120 centrado en (128,128) dentro de un lienzo de 256: la mitad de la caja era
  aire y los cubos salían diminutos. Recortado, pasan del 33 % al **61 %** de la caja.
- Con `prefers-reduced-motion` no se retira el dibujo: se congela en el fotograma 108, la mitad del
  ciclo, donde los cubos se leen como cubos.

`LoadingOverlay` lo envuelve y tiene dos alcances: `screen` para el login y `container` para taparse
dentro de un diálogo. En el diálogo va por la **ranura `overlay` de `Dialog`**, no dentro de
`children`: el cuerpo tiene su propio scroll y lo recortaría. Se usa en las dos esperas reales que
existen —resolver desde el diálogo de decisión y desde el acta— porque ambas escriben el reporte y
recargan la cola, y ninguna se puede interrumpir a medias.

> **El shader del login también pasó a monocromo**, y el primer intento falló: multiplicar la salida
> por un gris apenas desatura (saturación medida: 99). El arcoíris nace **dentro** del fragment
> shader, así que hay que colapsar a luminancia ahí (`uMono`). Con el tinte a 0,5 el gris pico daba
> 122 y el texto blanco del panel quedaba en 4,27:1; a **0,46** el pico es 115 y el blanco da
> **4,72:1**, que sí cumple AA. Medido con `gl.readPixels` sobre la salida real.

### 13.3 Los huecos de carga

Dos problemas distintos, y el síntoma era el mismo.

**No había ni un `loading.tsx` en el proyecto.** Sin esa frontera, al pulsar un enlace Next se queda
en la página anterior mientras resuelve la ruta: el clic parecía no hacer nada. Hoy `/dashboard`,
`/dashboard/users` y `/dashboard/reports` tienen el suyo, y **cada `page.tsx` lo reutiliza** como
`fallback` de su `<Suspense>`.

**El hueco saltaba del título a las filas.** No reservaba ni el bloque de pestañas con su buscador
(41 px más 24 de separación) ni la cabecera de la tabla (36 px): unos 100 px que aparecían de golpe.
Las primitivas nuevas están dimensionadas con medidas tomadas del DOM real:

| Pieza | Alto medido |
|---|---|
| `PageHeader` (resumen de dos líneas / de una) | 80,8 / 60,7 px |
| Fila de `Tabs` con acción | 40,8 px |
| Cabecera de tabla (`thead`) | 36,4 px |
| Fila de tabla | 48 px |
| `Stat` (tarjeta KPI) | 104 px |
| `SectionHeader` | 47,3 px |

`TableSkeleton` recibe además las **proporciones reales de las columnas** de cada tabla, medidas una
a una. Resultado, muestreando el DOM durante la transición:

| Ruta | Salto de la cabecera | Salto de las pestañas |
|---|---|---|
| Usuarios | −1,2 px | **0** |
| Reportes | +0,6 px | **0** |

El panel sí sigue creciendo hacia abajo —el hueco pinta 8 filas y la página trae 30—, pero nada de
lo que el administrador está mirando se mueve. `SkeletonRows` se eliminó al quedarse sin usuarios.

> **Parte de la lentitud que se siente en desarrollo no es del código.** Turbopack compila cada ruta
> en su primera visita: se midieron 15 s en el primer `/dashboard/users` y **169 ms** en caliente.
> En producción esa compilación no existe.

### 13.4 El avatar tenía 1,16:1

`boring-avatars` pinta **el fondo** con un color cualquiera de la paleta según el hash del nombre.
Con la paleta anterior a `analyst` —la cuenta con la que se entra— le tocaba `#ececec`: un disco casi
blanco sobre superficie blanca, **1,16:1**.

Se compararon 6 variantes × 4 paletas midiendo dos cosas: contraste del tono medio sobre blanco y
diferencia media de píxeles entre usuarios distintos. Con **todos los tonos oscuros** el fallo es
imposible, porque el fondo ya no puede tocarle claro.

| Paleta | Variante | Peor contraste | Distinción |
|---|---|---|---|
| anterior | `beam` | **1,16** | 80,8 |
| solo oscuros | `beam` | 2,47 | 47,7 |
| solo oscuros | **`bauhaus`** ← elegida | **3,03** | 35,4 |
| solo oscuros | `ring` | 3,26 | 35,2 |
| solo oscuros | `sunset` | 3,40 | 24,2 |

`bauhaus` por geometría: va con la marca triangular y con los cubos del cargador. Medido en el DOM
real ya montado: **3,28:1**.

### 13.5 Las filas del Resumen abren su diálogo

Los dos paneles con tabla del Resumen eran de solo lectura. Hoy la fila de **Accesos recientes** abre
la ficha del caso —la misma de Usuarios, no una copia— y la de **Casos resueltos** abre el acta.
Cada panel se parte en dos: el componente de servidor conserva la consulta y una tabla cliente
hermana aporta la interacción.

`ReportRecord` recibe `onResolve` **opcional**: sin él no ofrece resolver, que es lo correcto para un
panel que solo lista casos ya cerrados. Es preferible a pasarle una función vacía.

> **El primer intento metió una espera de casi medio segundo.** Al pulsar la fila se pedía la ficha a
> `/api/users/{id}`: **344-479 ms medidos, constantes**. La ruta es un `findUnique` por clave
> primaria, así que ese tiempo no es la consulta sino sobrecarga del framework en desarrollo. El
> arreglo no fue acelerar la petición sino **no hacerla**: `getUsersByIds()` trae las fichas de las
> cuentas de esos accesos en la misma renderización de servidor —una sola consulta por clave para las
> ~6 cuentas distintas de los 8 accesos— y la tabla las usa del lote. Queda una petición de respaldo
> por si alguna cuenta no viniera. Verificado: el diálogo abre con **0 peticiones a `/api/users/`**.

## 14. El reporte y el aviso (2026-08-31)

De un tablero con diez opciones de rediseño, Aron eligió **R1** y **T2**; el resto de superficies se
quedan como están y las opciones descartadas siguen ahí como banco de ideas.

### 14.1 `ReportRecord` — el reporte como acta

El diálogo del reporte era una rejilla de **seis `Field` idénticos** para los dos estados, con un
`if` en medio. Ahora se lee en el orden en que ocurrió: **detectado → por qué → decidido → aprendió**.

Tres cosas cambian de fondo:

- **El reporte guarda su propia explicación.** `Report.shap` (migración
  `20260831030000_report_shap`) congela las contribuciones del acceso que originó el caso. El aporte
  de la tesis es que cada decisión se explica; hasta ahora el artefacto archivado no guardaba ni una
  de las señales que la justificaron. Los reportes anteriores tienen `shap` nulo y el acta **lo dice**
  en vez de inventarlo.
- **La causa la nombra el modelo.** `buildReason()` miraba países, dispositivos, tasa de fallos e IP
  atacante, y nunca el SHAP: una cuenta de un país, un dispositivo y cero fallos se archivaba como
  «sin señales atípicas» aunque el modelo la hubiera bloqueado con 83,5. Hoy nombra las dos señales
  que más subieron el riesgo, y solo cae al heurístico si no hay ninguna.
- **Una sola forma de resolver.** El estado «En análisis» reusa la **escala de severidad** de
  [`case-actions.ts`](components/dashboard/case-actions.ts), la misma del diálogo de decisión. La
  rejilla 2×2 de cuatro botones sin criterio desaparece — era justo lo que esa escala decía haber
  sustituido.

> **Bug de datos, corregido y con test.** Al pulsar «Deshacer», el `PATCH` devolvía el estado a
> `investigating` y limpiaba `resolvedAt`, pero **nunca borraba `action`**: el reporte quedaba
> «En análisis» anunciando una decisión que ya no estaba tomada, y la cola la mostraba en su columna.
> `tests/route-handlers.test.ts` lo fija; sin el arreglo el test falla con
> `expected 'total' to be null`.

### 14.2 `Toast` — el plazo del «Deshacer», a la vista

Pintaba sobre `bg-ink`: un **cuarto plano** que Cuarzo no tiene (§11 declara tres). Hoy es una
superficie de tarjeta con `shadow-pop`, y los dos tokens invertidos que existían solo para él se
eliminaron.

La barra inferior consume los mismos 8 000 ms que el temporizador — la constante es una sola y viaja
del componente a la animación por `animationDuration`, para que no puedan separarse. Es la única
animación nueva y tiene trabajo: el «Deshacer» es la única salida de una acción que acaba de cambiar
el estado de una cuenta, y hasta ahora caducaba sin avisar. Con `prefers-reduced-motion` la barra
**no se muestra**: una que se vacía de golpe informa menos que ninguna.

### 14.3 Dos arreglos en `Dialog`

- **Fuera el `backdrop-blur-[2px]`.** `backdrop-filter` obliga al navegador a fotografiar y
  desenfocar todo lo que hay detrás, y aquí colgaba de un ancestro que anima `opacity`: se
  recalculaba en cada frame de los 180 ms. Peor al pasar de la ficha al diálogo de decisión, donde
  `AnimatePresence` mantiene la ficha montada mientras entra la otra y había **dos capas
  `backdrop-filter` a pantalla completa superpuestas**. Además el desenfoque decorativo no es de este
  sistema.
- **El bloqueo de scroll, antes de pintar.** `data-modal-open` se ponía en un `useEffect`, o sea
  después del pintado: la barra de scroll de 10 px desaparecía con el backdrop ya en pantalla y el
  fondo daba un salto. Ahora es `useLayoutEffect`, y `[data-app-scroll]` lleva
  `scrollbar-gutter: stable` para que ocultar la barra no ensanche el contenido.
- **Abrir la decisión ya no espera al POST.** `openDecision()` hacía `await startAnalysis()` antes de
  cambiar de vista: un viaje de red delante del diálogo. El caso se abre en segundo plano y
  `resolve()` lo crea igual si todavía no existe.

## 15. Pendientes

**Deuda de sistema**

- **La regla de «cero valores arbitrarios» ya no se cumple.** El `grep` de §3 devuelve hoy 8 líneas.
  Tres son excepciones defendibles y una es un descuido:
  - `login/page.tsx` — `drop-shadow-[…]`, `max-w-[19ch]`, `bg-white/85`: texto y tarjetas sobre un
    shader en movimiento. Ninguna de las tres sombras del sistema sirve para legibilidad sobre imagen.
  - `user-avatar.tsx` — la paleta va en hex porque `boring-avatars` recibe colores literales, no
    variables CSS.
  - `iridescence.tsx` — el degradado de reserva cuando no hay WebGL.
  - `nav-link.tsx` — **`text-[10px]` en la pestaña móvil rompe la escala de seis pasos.** Esto sí es
    un descuido: debería ser `text-2xs`.
  - `button.tsx` — `shadow-[0_1px_2px_rgba(11,11,11,0.18)]` en el primario debería ser un token
    (`--shadow-raised`), no un valor suelto.
- **`chart-2/3/4` solo los usa `ModelQuality`.** Con la distancia que permite el monocromo (§3.1),
  si no encuentran otro uso conviene revisar si el panel necesita cuatro series o le basta con el
  orden y la cifra.
- Sin modo oscuro: `color-scheme: light` fijo.

**Deuda de datos**

- **`listUsers` filtra el triage con `notIn`**: carga a memoria todos los `userId` con caso resuelto.
  Con 8 reportes es gratis; con 500 es un `NOT IN` de 500 literales. La solución limpia es declarar la
  relación `Report ↔ User` en el esquema y filtrar con `report: { isNot: { status: "resolved" } }`,
  pero eso exige una migración.
- **La lista de cuentas sigue trayendo `shap`** (734 B por fila, la mitad del peso de la fila).
  Sacarlo obliga a que la ficha del caso pida el perfil completo al abrirse.

**Verificación**

- **El `Toast` sigue sin comprobarse en pantalla.** El acta de §14.1 sí se verificó visualmente el
  2026-08-31 (se abre desde el Resumen y renderiza sus cuatro bloques, sin panel de resolver por
  estar el caso cerrado). El aviso y su barra de plazo solo están comprobados por contrato.
- **El movimiento del cargador no se ha visto correr.** El panel de navegador de estas sesiones está
  oculto (`document.hidden`), y ahí el navegador congela el bucle de fotogramas: se midieron **0
  fotogramas en 800 ms**. Está verificado que el SVG se construye (706 nodos) y su configuración de
  reproducción; el movimiento hay que confirmarlo en un navegador normal.

**Abiertos tras el piloto de la encuesta (2026-09-26)**

- **El acta no guarda los umbrales vigentes al decidir.** Los reportes anteriores al 2026-09-26 se
  decidieron con 0,4/0,7 (por eso «76,3 · Bloquear» convive con la leyenda «Bloquear ≥ 83»). Guardarlos
  exige una columna en `Report`.
- **`/dashboard` pesa 298 kB de First Load JS** frente a los 270 kB medidos el 31-08 (§12). No se ha
  atribuido el crecimiento.

**Banco de ideas**

- Del tablero de rediseño quedan sin aplicar **F1-F3** (ficha del caso, con la línea de tiempo de
  accesos) y **D1-D2** (diálogo de decisión). Con ellas siguen vivos sus hallazgos: la etiqueta
  «Riesgo máximo de sus accesos» que muestra la media, los porcentajes con denominador de un dígito y
  la frase repetida del pie del diálogo.

> **Ya resuelto** y retirado de esta lista: los tests de los Route Handlers
> (`tests/route-handlers.test.ts`, 13 casos; `tests/survey.test.ts`, 17), `MobileNav` convertida en
> `MobileTabs`, y `Authorization: Bearer` con `AUTH_REQUIRED=true` en el backend.

## 16. Generalización, índice de riesgo y privacidad (2026-09-26)

### 16.1 Nombre y marca: Atalaya

El producto deja de estar atado a una empresa. Cambian el nombre, la marca (la «A» con la silueta
encapuchada, trazada a SVG desde la imagen original y convertida en `app/favicon.ico` de 16 a 256 px)
y todos los textos que hablaban de un bróker: la consola sirve a *cualquier plataforma con inicio de
sesión*. «Acerca del sistema» decía dos cosas falsas y se corrigieron: el RBA no son «accesos reales»
sino un conjunto **sintetizado** a partir de un servicio real, y los ataques no están «por debajo del
3 %» sino en torno al 10 % de los accesos. La clave del rail pasó a `atalaya:sidebar-collapsed`, así
que la preferencia de colapso se reinicia una vez.

### 16.2 «Por qué este riesgo» ahora dice algo

La explicación mostraba «Frecuencia del país · 0,219 · +1,45»: la etiqueta describía la
**codificación**, no la señal. Con la codificación por frecuencia cada país y cada ASN tienen un valor
propio, así que ese aporte significa «el acceso viene de Estados Unidos, y en el histórico el 31,2 %
de los accesos desde allí vino de IPs atacantes». Eso es lo que muestra ahora:

- **Nombre de la señal, no de la columna:** «País de la IP», «Red de la IP (ASN)» —con un ⓘ que
  explica qué es un ASN—, «Resultado del acceso», «Hora del acceso»…
- **El valor real:** bandera y nombre del país, `AS393398`, «Fallido», «03 h UTC».
- **La razón con datos:** la tasa histórica de ataque de ese país o esa red frente a la media
  (9,7 %), que llega de `/score/explain` o del SHAP precalculado (`raw` + `context`). Cuando el signo
  del aporte no sigue esa tasa —el 2-5 % de los casos, por interacciones o por categorías raras que
  la frecuencia agrupa— lo dice en vez de callarlo.
- **El acceso que se explica:** «Acceso analizado · 25 feb 2020, 02:02 UTC · Estados Unidos ·
  AS393398 · mobile · exitoso». Antes se explicaba un acceso que la ficha no enseñaba.
- **La referencia, en claro:** «Punto de partida 49,3 → índice 83,1», con un ⓘ que avisa de que el
  punto de partida no es el riesgo medio de la plataforma (el ponderado de clases lo sitúa cerca de 50).

`signalLabel()` escribe la señal **con su valor**. La etiqueta anterior decía «Acceso exitoso» fuera
cual fuera el valor, y el reporte ATO-3019 se archivó con ese motivo cuando el acceso había fallado.

`RiskBar` enseña las zonas en una leyenda de una línea («Permitir < 73 · Verificar MFA 73–83 ·
Bloquear ≥ 83»): con los umbrales nuevos las etiquetas centradas se pisaban. Con `meaning` añade
«En esta banda, 63 de cada 100 accesos de prueba venían de IPs atacantes», leído de
`/metrics/risk-index`, y **solo** si `thresholds_match` es cierto.

`formatRisk()` **trunca** en lugar de redondear: 0,8296 se leía «83» con la decisión «Verificar MFA»
al lado, justo por debajo del umbral de bloqueo. La cifra mostrada ya no puede cruzar un umbral que
la decisión no cruzó. Y la ficha usa UTC en todas partes, como el modelo: el mismo acceso aparecía a
las 02:02 en la explicación y a las 21:02 del día anterior en la lista.

«Probar el scorer» usaba Perú y Rusia; el modelo no conoce esas redes, y el «acceso sospechoso»
puntuaba 39,8, o sea **Permitir**. Además listaba como causa las `reasons` heurísticas (dispositivo
nuevo, fallos), que no son lo que mueve al modelo. Hoy compara Noruega/AS29695 (3,4) con Estados
Unidos/AS393398 (86,9) y enseña las dos señales que más pesaron, vía `/score/explain`.

### 16.3 El identificador, difuminado

El `user_id` ya era un seudónimo (SHA-256 truncado con sal), pero se pintaba entero en ocho sitios.
`MaskedId` enseña los cuatro primeros y los cuatro últimos caracteres y **difumina un relleno fijo**
en el centro. No se difumina el tramo real a propósito: un `filter: blur` sobre el texto verdadero se
copia, se encuentra con Ctrl+F y se lee en DevTools. El relleno lleva `select-none`, las piezas
visibles `aria-hidden`, y el lector de pantalla oye «Cuenta terminada en 3990». La ficha permite
**revelar** el identificador completo y copiarlo (el administrador lo necesita para actuar sobre la cuenta
en la plataforma); se vuelve a ocultar a los 15 s. Para que el título del diálogo use el mismo estilo,
`Dialog` recibe `title: ReactNode`.

El enmascarado es minimización en la presentación: el seudónimo completo sigue viajando en las
respuestas de la API, porque la consola lo necesita. La protección de fondo es la sesión (§16.4).

### 16.4 La sesión protege los datos de Next

FastAPI exigía JWT, pero las rutas de Next no: medido el 2026-09-26, `GET /api/users` sin credenciales
devolvía **200** con las 49 989 cuentas del triage, `GET /api/survey?format=csv` exportaba las
respuestas y `/dashboard/users` servía 470 KB de HTML con los datos incrustados por el render de
servidor. Hoy:

- el login guarda el mismo JWT en una **cookie httpOnly** (`POST /api/session`, que además comprueba
  la firma y avisa si la `SECRET_KEY` del frontend no coincide con la del backend);
- [`middleware.ts`](middleware.ts) valida esa cookie —HS256 con Web Crypto y `exp` vigente— antes de
  servir `/dashboard/*` y `/api/*`: sin ella, las páginas redirigen al login (307) y la API responde 401;
- el cierre de sesión la borra (`DELETE /api/session`).

Son dos archivos nuevos y no uno porque una cookie httpOnly no se puede fijar desde JavaScript, y el
middleware es la única convención de Next que intercepta la petición antes del render de servidor.
`research/load/capture_console.py` siembra la misma cookie para poder fotografiar la consola.

### 16.5 Encuesta: respuestas reales y piloto, aparte

`SurveyResponse.simulated` (migración `20260926120000_survey_simulated`) separa el piloto simulado de
las respuestas reales. `GET /api/survey` devuelve el ISA y el α de las reales y, en `pilot`, los del
piloto; el CSV acepta `source=real|simulated|all` y por defecto exporta solo las reales. La página
enseña «Aún no hay respuestas reales: el ISA oficial queda sin medir» y, debajo, el piloto rotulado
«Simulación». `pnpm db:seed` carga las 12 respuestas del piloto desde
`research/docs/experiments/2026-09-26-encuesta-piloto-simulado.csv`.

> La base no tenía historial de migraciones (`_prisma_migrations`): se había reconstruido sin él. Se
> comprobó con `prisma migrate diff --from-url` —lectura, sin base sombra— que el esquema real coincidía
> con las diez migraciones, se registraron con `migrate resolve --applied` y se aplicó la nueva.

### 16.6 Datos que la consola envía o muestra

- **Las bandas del filtro salen de `/health`.** `lib/users.ts` fijaba 0,4 y 0,7 a mano: con otros
  umbrales, la lista filtrada por «Bloquear» habría contradicho a sus propias insignias.
- **El evento de `/feedback` es el acceso real.** `buildEvent()` fijaba como país habitual el primer
  país *distinto* del de la IP —forzando «país distinto al habitual» en cualquier cuenta con dos
  países—, inventaba intentos fallidos a partir de la tasa y no enviaba el ASN. El loop adaptativo
  reentrenaba con esos eventos. Ahora reenvía `shap.event`: país, ASN, hora, RTT y dispositivo del
  acceso que el administrador juzgó.
- **El motivo de un reporte se deriva de su SHAP congelado** (`caseReason`), con el texto guardado solo
  como respaldo. Dos reportes (ATO-3003 y ATO-3004) llevaban un SHAP escrito a mano el 31-08 —con
  `mfa_used`, que ni siquiera es una variable del modelo—; se sustituyó por el SHAP real de esas cuentas.

### 16.7 Verificación

`pnpm typecheck`, `pnpm lint`, `pnpm build` y 30 tests de Vitest en verde. En el navegador: login con
la cookie nueva, `/dashboard` sin sesión → login, ficha con el acceso analizado y la tasa histórica,
motivos de la cola de reportes, encuesta con el piloto aparte, identificadores difuminados sin el
tramo real en el DOM. Las figuras `fig-consola-*` se regeneraron desde el build de producción.

---

## 17. Escenario de adaptación con drift natural (2026-09-26)

El panel «Adaptación en runtime» enseñaba ceros: TPM 0 %, 0 / 0 reentrenos, Tad sin valor. Eran
cifras honestas —nadie había etiquetado casos que dispararan un ciclo—, pero no dejaban ver el loop.
Inventar actividad en producción no era opción, así que el panel añade debajo un **escenario aislado**:
el botón «Ejecutar escenario» llama a `POST /adaptive/scenario`, que reproduce 3 000 accesos
del RBA (junio de 2020 y enero de 2021) por el mismo `AdaptiveLoop` en un directorio temporal. La
insignia «Aislado · no cambia el modelo servido» lo dice, y los contadores de arriba siguen siendo los
del servicio en vivo.

- **Gráfico:** error medio del modelo vigente por tramos de 100 accesos, con la época nueva
  sombreada y marcas de «Cambio de época», «Drift» (primera alerta de ADWIN) y «Promoción».
- **Indicadores:** accesos hasta la detección y hasta la primera promoción, con el margen por el que
  el retador ganó el gate; error antes y después del cambio; y **AUPRC tras adaptar**: la diferencia
  de AUPRC (y de AUC, en la pista) frente al campeón original sobre los mismos accesos posteriores a
  la promoción.
- **Se quitó «Error tras adaptar».** El error cae de 0,398 a 0,137 al promover, pero sobre todo porque
  el retador sale calibrado a la prevalencia (el campeón usa `scale_pos_weight`). Mostrarlo en verde
  habría vendido una mejora que el AUPRC no confirma (−0,015). Una nota bajo el gráfico lo explica.
- **El escenario no cuenta como latencia.** `apiFetch` registra el `X-Response-Time` de cada petición
  para el LP95 en vivo; los ~6 s de cómputo del escenario lo dominaban (el indicador pasó de 11 ms a
  6 312 ms tras una ejecución). `runScenario()` llama sin registrar.
- **Honestidad del término:** «drift natural», no «real»: el RBA es sintetizado; lo natural es que el
  cambio viene en los datos y no lo inducimos nosotros.

**Verificación:** `pnpm typecheck`, `pnpm lint`, Prettier, `pnpm build` y 31 tests de Vitest (el
nuevo cubre el 409 del identificador repetido). En el navegador, sobre el build de producción: el
botón pasa por «Reproduciendo…», el informe cuadra con `2026-09-26-escenario-adaptacion-rba.md` y la
latencia del sidebar no cambia tras ejecutarlo. Se recapturaron las figuras 03 (drift), 05 (encuesta,
con el campo del identificador bajo su etiqueta) y el contrato OpenAPI.

---

## 18. Observaciones del jurado: feedback por caso, AUPRC del gate y llegada de etiquetas (2026-11-17)

- **Un caso, una etiqueta.** Resolver, pulsar «Deshacer» (en la barra de la ficha o en el aviso de
  Usuarios) y volver a resolver mandaba el mismo acceso dos veces a `POST /feedback`: inflaba el
  feedback, ADWIN y el contador de 50. `use-case-report.ts` envía ahora `case_id` = `userId` (hay un
  reporte por cuenta; al reabrir, Postgres borra la acción, así que el frontend no podía saber si ya
  la había mandado). La barra del caso lee `case_status`: «alimentó el loop adaptativo» (`new`), «ya
  estaba en el loop adaptativo: no se contó dos veces» (`repeated`) o «corrigió su etiqueta en el
  loop adaptativo» (`corrected`). Una API anterior sin `case_status` se lee como `new`.
- **El gate con su AUPRC.** En «Primera promoción», la pista dice «gana el gate por +0,001 de AUC ·
  AUPRC −0,030 en ese holdout», y la tarjeta toma el tono de aviso cuando ese AUPRC es menor. El
  gate sigue decidiendo por AUC; el tooltip lo aclara. Es la obs. 2 del jurado
  (`2026-11-17-observaciones-jurado.md` §2.2).
- **Login con `<main>`.** Lighthouse marcaba la falta del landmark principal; con él, accesibilidad
  pasa de 98 a 100 (escritorio). El SEO queda en 63 a propósito: la consola no debe indexarse.
- **Cómo llegan las etiquetas (obs. 3).** Sobre el botón del escenario, dos grupos de opciones
  (`role="radiogroup"`, componente `Choice` del propio panel): **Etiquetas** —«Todas, al instante»
  (por defecto, el escenario publicado), «30 % al azar», «10 % al azar» y «Solo casos marcados»
  (riesgo ≥ 73)— y **Retraso** —ninguno, 100 o 500 accesos—. Una frase debajo describe la elección.
  Cambiar de opción borra el informe anterior, para que nunca se lea uno de otra configuración. El
  informe añade «Llegaron al loop N de 3 000 etiquetas (M de accesos posteriores al cambio)». Si no
  hay alerta, las tarjetas no quedan en «—»: «Detección de ADWIN» dice **Sin alerta** (en tono de
  aviso si el error del modelo subió) con el porqué en la pista, «le llegó un error de 0,602 → 0,672»
  (`labeling.adwin_error_*`), y «Primera promoción» dice **Ninguna** con «sin alerta no hay
  reentrenamiento». La unidad «accesos» solo acompaña a un número. El gráfico sigue mostrando el
  error sobre todos los accesos: con «Solo casos marcados» sube de 0,212 a 0,401 sin marca de
  «Drift», que es el punto de la demostración.
  Las cifras son las de `2026-11-17-disponibilidad-etiquetas.md` (semilla 42).
- **Encuesta: α e ISA por dimensión (obs. 4).** La tabla de resultados añade **ISA** y **Alfa** por
  dimensión (`blockAlpha` y `isa` en `lib/survey.ts`; K = ítems del bloque, como
  `survey_stats.py`). El α bajo 0,70 va en tono de aviso: D1, D2, D3 y D6, el bloque de HE4. La
  tarjeta global pasa a «Alfa de Cronbach · 19 ítems», para no confundirla con la del bloque. El
  encabezado dice «Alfa» y no «α», porque en mayúsculas sería «Α» y se leería como una A.
  `cronbachAlpha` (K = 19) no cambia. Verificado contra `/api/survey`: α 0,6600 · 0,6571 · 0,5565 ·
  0,7306 · 0,7664 · 0,5864 e ISA del bloque hasta 78,89 % en D6, idénticos al análisis fechado.

**Verificación:** `pnpm typecheck`, `pnpm lint`, 31 tests de Vitest y `pnpm build`. En el navegador,
sobre el build de producción y con la base respaldada antes y restaurada después: resolver → «Deshacer»
→ resolver respondió `new` y luego `repeated` con `n_feedback` 2 (un registro por caso); la corrección
de etiqueta respondió `corrected` sin sumar. Selector: «Todas, al instante» da +163 / +213 y 3 000
etiquetas; «Solo casos marcados», 965 etiquetas (598 posteriores), «Sin alerta» con 0,602 → 0,672 y
«Ninguna»; «30 % al azar» con 100 accesos de retraso, +718 / +1 021 y 34 que no llegaron, igual que
el CSV. La API coincide con las 33 filas del CSV. Sin errores de consola; también en vista angosta.

**Figuras recapturadas (2026-11-17)** con `python -m research.load.capture_console --console
http://localhost:3001`: cambian `fig-consola-03-drift.png` (figura 17), `fig-consola-05-encuesta.png`
(19) y `fig-openapi-contrato.png` (7). Las demás salieron iguales; el login (12) y el resumen (13) solo
variaban en el shader animado y en la latencia en vivo, y se dejaron como estaban. La barra del caso
con el estado del loop no sale en ninguna figura: la ficha capturada es la de un caso sin resolver.

**Por qué 259 940 y 209 959 no se contradicen.** «Accesos evaluados» (Resumen) suma `users.n_logins`:
todos los accesos de las 50 000 cuentas, puntuados al exportar. «209 959 accesos del dataset RBA» (pie
de la tabla y login) cuenta `login_events`: solo los 6 más recientes de cada cuenta, los que la consola
guarda uno a uno (`export_users_dataset.py`, `g.tail(6)`). Los rótulos no se cambiaron porque la tesis
y sus capturas citan esas cifras.

---

## 19. Revisión previa a la sustentación (2026-11-23)

Recorrido completo de la consola con Playwright sobre el build de producción (3001), con la base
respaldada antes (`pg_dump --clean --if-exists`) y restaurada después. Todas las cifras que muestra la
consola se contrastaron con la API, con Postgres y con los documentos fechados: D3, bandas del índice,
experimento F4, los dos escenarios del guion y la encuesta coinciden al decimal.

- **Resolver desde el acta no alimentaba el loop (bug).** En Reportes, «Resolver el caso» solo hacía
  `PATCH /api/reports/{id}`; nunca `POST /feedback`. Aun así, la fila «Aprendió» afirmaba que el caso
  había entrado al loop. `reports-view.tsx` envía ahora lo mismo que la ficha: el acceso analizado de
  la cuenta (`buildEvent`) con `case_id` = `userId`, así que tampoco cuenta dos veces. Como en la
  ficha, el feedback es best-effort: si no responde, «Aprendió» lo dice (`loopFailed`) en vez de
  afirmarlo.
- **El acta preselecciona la recomendación del modelo.** Antes partía siempre de «Falso positivo»,
  también en un Bloquear. Ahora usa `RECOMMENDED[decision]`, con la insignia «Sugerido» y el botón
  «Resolver como …», igual que el diálogo de decisión. La figura 16 (acta resuelta) no cambia.
- **Usuarios, priorizadas por riesgo.** La lista se ordenaba por `id` y la figura 14 («Cuentas
  priorizadas por riesgo») mostraba cuentas con riesgo 0–33. Ahora ordena por `risk_max` descendente
  (desempate por `id`, paginación estable; 0,4 ms con el índice existente). **Figura 14 recapturada**
  (`fig-consola-02-usuarios.png`, 1600 × 1803) con el mismo procedimiento que `captura_vista` de
  `research/load/capture_console.py` (viewport 1600 × 1000, alto de `[data-app-scroll]`), porque al
  Playwright de Python le faltaba su Chromium. Hay que sustituirla también en el Word.
- **Búsqueda sin distinguir mayúsculas** en Usuarios y Reportes (`mode: "insensitive"`): «FFF7» no
  encontraba nada y «fff7» encontraba 9 cuentas.
- **Aviso al resolver desde el Resumen.** El diálogo se cerraba sin constancia; ahora sale el mismo
  `Toast` que en Usuarios, con el código del reporte y «Deshacer».
- **Concept drift: contadores en vivo frente al escenario.** La cabecera «Adaptación en runtime»
  dice, visible y no solo en el tooltip, que sus contadores son del servicio en vivo y que el
  escenario corre aparte (la confusión que el guion de la demo pedía aclarar de palabra).
- **La clase positiva se llama «IP atacante», no «fraude».** La matriz de confusión del detalle de
  cada modelo y los tooltips de «Calidad de los modelos» decían «fraude» para `is_attack_ip`, la
  etiqueta sustituta de la obs. 1 del jurado. Ahora dicen «IP atacante» y la nota aclara que no es
  ATO confirmado. El tooltip de AUPRC además afirmaba «el fraude está por debajo del 3 %»: en el test
  del benchmark las IP atacantes son 5 188 de 60 000 (≈ 9 %).
- **Menores:** «1 espera decisión» en singular en el KPI; la etiqueta «azar» de la curva PR pasa a la
  izquierda (toda curva PR termina en recall 1 y precisión = prevalencia, justo donde estaba).

**Segunda iteración (misma fecha): entradas límite, teclado y contingencias.**

- **El foco no entraba en la ficha (a11y).** `UserCaseDialog` devuelve `null` sin cuenta, así que la
  ficha se monta ya abierta; en ese primer render `Dialog` tiene `mounted = false`, no pinta el panel,
  y el efecto que lo enfoca no se repetía. El foco se quedaba en la fila y Tab recorría las cuentas
  **detrás** del modal (`aria-modal="true"`). Ahora el efecto depende de `mounted` y, si el foco está
  fuera del panel, Tab lo mete dentro. Verificado en la ficha de Usuarios y del Resumen y en el acta.
- **La búsqueda trataba `%` y `_` como comodines** («%» devolvía las 49 989 cuentas): `likeLiteral()`
  en `lib/utils.ts` los escapa en Usuarios y Reportes.
- **`POST /api/reports` aceptaba `riskScore` fuera de 0–1** (con 5 creaba el reporte). Ahora 400.
  No se exige que la cuenta exista: no hay FK por diseño y los tests crean reportes de cuentas libres.
- **Login con campos vacíos** llamaba a la API y respondía «Usuario o contraseña incorrectos»; ahora
  pide «Escribe el usuario y la contraseña.» sin petición.

Comprobado sin cambios: validación de FastAPI (hora, RTT, fallos, cuerpo del escenario, CORS), sesión
caducada a mitad de uso (vuelve al login con aviso y limpia el token), doble clic en «Entrar» y en
«Ejecutar escenario» (una sola petición; las opciones se bloquean mientras corre), «30 % al azar»
igual al CSV (912 / 463), envío real de la encuesta (201, n = 13, texto con `<script>` guardado como
texto), copiar el identificador, barra lateral colapsada persistente y **API caída**: la consola marca
«Sin conexión», los paneles avisan, Usuarios sigue (Postgres) y al volver la API se recupera sola.

Se descartó un supuesto bug de carrera (resolver antes de que termine «Iniciar análisis»): el botón
del diálogo queda deshabilitado mientras `submitting`, así que no es alcanzable desde la UI.

**Verificación:** typecheck, lint, Prettier, 31 tests de Vitest y `pnpm build`; en el navegador, los
cuatro arreglos y el camino de fallo del loop (con `/feedback` cortado).
