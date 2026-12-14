"""Capturas reproducibles de la consola y de OpenAPI para las figuras del Capítulo IV (G9).

La consola guarda el JWT en `localStorage` (para FastAPI) y en la cookie httpOnly que valida
`middleware.ts`, así que un `--screenshot` de Chrome plano solo captura el redirect al login.
Aquí se pide el token a `/auth/login` y se siembran las dos copias **antes** de cargar la página.

Requiere (solo en local, NO va en requirements*.txt para no tocar el CI):
    pip install playwright && playwright install chromium

Uso (con la API en :8000 y la consola en :3000):
    python -m research.load.capture_console
    python -m research.load.capture_console --decision   # añade fig-consola-08 (ver aviso)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[2]
FIGURES = REPO / "research" / "docs" / "figures"
# Las dos de MLflow viven con los diagramas, no con las figuras del capítulo.
ARQUITECTURA = REPO / "research" / "docs" / "architecture"

# Vistas completas. (archivo, ruta, autenticado, descripción para el índice)
PANTALLAS = [
    (
        "fig-consola-00-login.png",
        "/login",
        False,
        "Acceso: panel monocromo y formulario",
    ),
    (
        "fig-consola-01-resumen.png",
        "/dashboard",
        True,
        "Resumen: 4 KPI, accesos recientes del RBA",
    ),
    (
        "fig-consola-02-usuarios.png",
        "/dashboard/users",
        True,
        "Cuentas priorizadas por riesgo",
    ),
    (
        "fig-consola-03-drift.png",
        "/dashboard/drift",
        True,
        "Concept drift: estático vs adaptativo y escenario de runtime ejecutado",
    ),
    (
        "fig-consola-04-reportes.png",
        "/dashboard/reports",
        True,
        "Cola de reportes y decisiones",
    ),
    (
        "fig-consola-05-encuesta.png",
        "/dashboard/survey",
        True,
        "Instrumento del Anexo 2",
    ),
]


def token(api: str, usuario: str, clave: str) -> str:
    payload = json.dumps({"username": usuario, "password": clave}).encode()
    req = urllib.request.Request(
        f"{api}/auth/login", data=payload, headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())["access_token"]


def alto_real(page) -> int:
    """Alto del contenido del dashboard.

    El shell no desplaza el `body`: el scroll vive en un div interno
    (`[data-app-scroll]`), así que `full_page=True` recorta todo lo que pase del
    viewport. Se mide el scroller y se agranda la ventana antes de capturar.
    """
    return page.evaluate("""() => {
            const s = document.querySelector('[data-app-scroll]');
            const alto = s ? s.scrollHeight : document.body.scrollHeight;
            return Math.min(Math.ceil(alto) + 40, 6000);
        }""")


def ejecutar_escenario(page) -> None:
    """La figura del drift enseña el escenario ejecutado: es aislado, no cambia el servido."""
    page.get_by_role("button", name="Ejecutar escenario").click()
    page.get_by_role("button", name="Repetir escenario").wait_for(timeout=120_000)
    page.wait_for_timeout(1500)


def captura_vista(
    page, url: str, destino: pathlib.Path, ancho: int, alto: int, antes=None
) -> None:
    page.set_viewport_size({"width": ancho, "height": alto})
    page.goto(url, wait_until="networkidle", timeout=120_000)
    page.wait_for_timeout(2500)  # deja acabar las animaciones de entrada
    if antes is not None:
        antes(page)
    necesario = alto_real(page)
    if necesario > alto:
        page.set_viewport_size({"width": ancho, "height": necesario})
        page.wait_for_timeout(600)
    page.screenshot(path=str(destino))


def captura_dialogo(page, destino: pathlib.Path, ancho: int, alto: int) -> None:
    """El diálogo es `fixed` y centrado: se captura el viewport, no la página."""
    page.set_viewport_size({"width": ancho, "height": alto})
    page.wait_for_selector('[role="dialog"]', timeout=30_000)
    page.wait_for_timeout(1800)
    page.screenshot(path=str(destino))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Capturas de la consola y de OpenAPI (G9)."
    )
    # `localhost` y no `127.0.0.1`: el CORS del backend solo admite
    # http://localhost:3000. Con la IP el origen no casa, las llamadas a FastAPI
    # fallan y las figuras salen con «Sin conexión» y los paneles en error.
    parser.add_argument("--api", default="http://localhost:8000")
    parser.add_argument("--console", default="http://localhost:3000")
    parser.add_argument("--out-dir", default=str(FIGURES))
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=1000)
    parser.add_argument("--user", default="analyst")
    parser.add_argument("--password", default="atalaya-demo")
    parser.add_argument(
        "--mlflow",
        metavar="URL",
        help=(
            "captura las dos figuras de MLflow desde esa UI (p. ej. http://localhost:5000). "
            "Levantarla contra el almacén REAL: "
            "cd research ; MLFLOW_ALLOW_FILE_STORE=true mlflow ui --backend-store-uri ./mlruns"
        ),
    )
    parser.add_argument(
        "--decision",
        action="store_true",
        help="captura el diálogo de decisión; OJO: abrirlo INSERTA un caso «En análisis»",
    )
    args = parser.parse_args()

    from playwright.sync_api import sync_playwright

    out = pathlib.Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    jwt = token(args.api, args.user, args.password)
    print(f"[auth] token de {len(jwt)} caracteres")

    hechas: list[str] = []
    with sync_playwright() as pw:
        navegador = pw.chromium.launch()
        ctx = navegador.new_context(
            viewport={"width": args.width, "height": args.height}
        )
        # El token debe existir ANTES del primer render, o el layout redirige a /login.
        ctx.add_init_script(
            f'window.localStorage.setItem("ato_token", "{jwt}");'
            f'window.localStorage.setItem("ato_user", "{args.user}");'
        )
        # La misma cookie que pone /api/session al entrar: sin ella el middleware devuelve al login.
        ctx.add_cookies(
            [
                {
                    "name": "atalaya_session",
                    "value": jwt,
                    "url": args.console,
                    "httpOnly": True,
                    "sameSite": "Lax",
                }
            ]
        )
        page = ctx.new_page()

        for archivo, ruta, _auth, descripcion in PANTALLAS:
            antes = ejecutar_escenario if ruta == "/dashboard/drift" else None
            captura_vista(
                page, f"{args.console}{ruta}", out / archivo, args.width, args.height, antes
            )
            print(f"[consola] {archivo}  ({descripcion})")
            hechas.append(archivo)

        # --- Ficha del caso con la explicación SHAP: el aporte central de la tesis ---
        page.set_viewport_size({"width": args.width, "height": args.height})
        page.goto(
            f"{args.console}/dashboard/users", wait_until="networkidle", timeout=120_000
        )
        page.wait_for_selector('tr[role="button"]', timeout=60_000)
        # Filtra a «Bloquear»: en una cuenta de riesgo bajo la columna «suben el
        # riesgo» sale casi vacía y la figura no enseña lo que tiene que enseñar.
        page.get_by_role("tab", name="Bloquear").click()
        page.wait_for_timeout(2000)
        page.locator('tr[role="button"]').first.click()
        # Más alto que el resto: la explicación SHAP tiene que entrar en la figura.
        captura_dialogo(page, out / "fig-consola-06-caso-shap.png", args.width, 1750)
        print("[consola] fig-consola-06-caso-shap.png  (ficha del caso con SHAP)")
        hechas.append("fig-consola-06-caso-shap.png")

        if args.decision:
            page.get_by_role("button", name="Iniciar análisis").click()
            captura_dialogo(
                page, out / "fig-consola-08-decision.png", args.width, args.height
            )
            print("[consola] fig-consola-08-decision.png  (escala de severidad)")
            hechas.append("fig-consola-08-decision.png")
        page.keyboard.press("Escape")
        page.wait_for_timeout(500)

        # --- Acta de un reporte resuelto: detectado -> por qué -> decidido -> aprendió ---
        page.goto(
            f"{args.console}/dashboard/reports",
            wait_until="networkidle",
            timeout=120_000,
        )
        page.wait_for_selector('tr[role="button"]', timeout=60_000)
        # Filtra a «Resuelto»: el acta completa —detectado, por qué, decidido
        # y aprendió— solo existe en un caso cerrado. Sin filtrar sale el más
        # reciente, que suele estar «En análisis» y enseña media figura.
        page.get_by_role("tab", name="Resuelto").click()
        page.wait_for_timeout(2000)
        # Un caso bloqueado: el de riesgo bajo apenas tiene señales que enseñar.
        page.locator('tr[role="button"]', has_text="Bloquear").first.click()
        captura_dialogo(
            page, out / "fig-consola-07-acta-reporte.png", args.width, args.height
        )
        print("[consola] fig-consola-07-acta-reporte.png  (acta del reporte)")
        hechas.append("fig-consola-07-acta-reporte.png")

        # --- MLflow: evidencia del loop champion-challenger (D2) ---
        # No se repite el experimento: se fotografían LAS MISMAS corridas del
        # 2026-08-17 que ya sostienen las cifras citadas de D2.
        if args.mlflow:
            page.set_viewport_size({"width": args.width, "height": args.height})
            # El id del experimento se resuelve por nombre: cambia entre almacenes.
            exp = page.request.post(
                f"{args.mlflow}/api/2.0/mlflow/experiments/search",
                data={"max_results": 50},
            ).json()["experiments"]
            eid = next(
                e["experiment_id"] for e in exp if e["name"] == "runtime-retraining"
            )
            # `networkidle` no sirve: la UI de MLflow sondea y nunca queda ociosa.
            page.goto(
                f"{args.mlflow}/#/experiments/{eid}",
                wait_until="domcontentloaded",
                timeout=120_000,
            )
            # MLflow 3.x abre en «Traces» (vista GenAI); las corridas están en
            # «Model training». Sin este clic se fotografía una pantalla vacía.
            page.get_by_text("Model training", exact=True).first.click()
            page.wait_for_selector("text=xgboost-feedback", timeout=60_000)
            page.wait_for_timeout(2500)
            page.screenshot(path=str(ARQUITECTURA / "mlflow-runtime.png"))
            print("[mlflow] mlflow-runtime.png  (los 2 ciclos del experimento)")
            hechas.append("mlflow-runtime.png")

            page.get_by_text("xgboost-feedback-3362ev", exact=False).first.click()
            page.wait_for_timeout(4000)
            page.screenshot(path=str(ARQUITECTURA / "mlflow-runtime-promocion.png"))
            print("[mlflow] mlflow-runtime-promocion.png  (el ciclo promovido)")
            hechas.append("mlflow-runtime-promocion.png")

        # --- Contrato OpenAPI ---
        page.set_viewport_size({"width": args.width, "height": args.height})
        page.goto(f"{args.api}/docs", wait_until="networkidle", timeout=120_000)
        page.wait_for_timeout(2000)
        page.screenshot(path=str(out / "fig-openapi-contrato.png"), full_page=True)
        print("[api] fig-openapi-contrato.png  (contrato OpenAPI de la API)")
        hechas.append("fig-openapi-contrato.png")

        ctx.close()
        navegador.close()

    print(f"[figuras] {len(hechas)} capturas en {out}")


if __name__ == "__main__":
    main()
