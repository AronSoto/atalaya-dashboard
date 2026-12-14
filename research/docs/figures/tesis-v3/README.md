# Figuras de la tesis v3

Las 27 figuras de `Tesis_Soto_Picon_Completa_v3.docx` (2026-10-02), tal como entraron en el
documento, y el generador de 16 de ellas. Vienen de `generador_tesis_v3.zip` (`tesis/fig4/` y
`tesis/v3/figs/`). Del código solo cambió lo que ataba los scripts al entorno donde se armó la
tesis: las rutas absolutas (`/tmp/tesis/...`, `/mnt/user-data/...`) ahora son relativas a esta
carpeta, y `diagramas.py` carga Mermaid 11.4.1 desde jsDelivr en lugar de una copia local.

El número y el epígrafe de cada figura están en `../2026-08-22-indice-figuras.md` §0.

| Script | Genera | Lee |
|---|---|---|
| `graficos.py` | `fig-d3-curvas`, `fig-d4-drift-estatico-vs-adaptativo`, `fig-d5-latencia-vs-concurrencia`, `fig-d6-indice-bandas`, `fig-d6-indice-senales`, `fig-gantt` | `backend/app/data/{model_metrics,drift_timeline,risk_index}.json`, `research/docs/experiments/load_20260817_score_u{1,10,25,40}_stats.csv` y el cronograma escrito en el propio script |
| `fig_fases.py` | `fig-fases-metodologia` | — |
| `fig_proceso.py` | `fig-proceso-actual-propuesto` | — |
| `diagramas.py` | los ocho `c4-*` y `uml-*` | `research/docs/architecture/*.mmd` |
| `estilo.py` | — | paleta, tipografía y formato comunes |

Las otras once no se generan aquí. Son las capturas del repositorio (`fig-consola-00` a `07`,
`fig-openapi-contrato`, `mlflow-runtime` y `mlflow-runtime-promocion`) con un marco gris de 2 px
(`#c3c2b7`); por dentro son idénticas a las de `research/docs/figures/` y
`research/docs/architecture/`. Las ocho de la consola son anteriores a los textos de la v3: las
rehechas el 2026-10-02 están en `research/docs/figures/` (índice §2) y son las que deben sustituirlas
en la tesis.

## Regenerar

Cada script escribe en esta carpeta, sobre las imágenes de la tesis. Necesita Python 3 con
matplotlib y Pillow, la fuente Liberation Sans (sin ella matplotlib usa otra y la figura cambia) y,
solo para `diagramas.py`, Playwright con Chromium. Desde la raíz del repositorio:

```bash
python research/docs/figures/tesis-v3/graficos.py          # o solo algunas: graficos.py curvas gantt
python research/docs/figures/tesis-v3/fig_fases.py
python research/docs/figures/tesis-v3/fig_proceso.py
python research/docs/figures/tesis-v3/diagramas.py
```

Sin Python en el equipo, con Docker; la imagen de Playwright trae Chromium y Liberation Sans, pero
no el paquete de Python (PowerShell, desde la raíz):

```powershell
docker run --rm -v "${PWD}:/repo" -w /repo mcr.microsoft.com/playwright/python:v1.63.0-noble `
  sh -c "pip install -q --break-system-packages playwright==1.63.0 matplotlib pillow && python research/docs/figures/tesis-v3/diagramas.py"
```

Comprobado el 2026-10-02 con esa imagen (matplotlib 3.11.2, Pillow 12.3.0): los ocho diagramas
salen idénticos píxel a píxel a los de la tesis. Las figuras de matplotlib conservan datos, rótulos y
estilo, pero cambian de 1 a 10 px de tamaño y en el suavizado del texto, porque la tesis se dibujó
con otra versión de la biblioteca. Si eso no interesa, `git restore` devuelve las de la tesis.
