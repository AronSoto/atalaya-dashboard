"""Renderiza los diagramas Mermaid (.mmd) a SVG y PNG.

Los ocho diagramas de arquitectura tienen su fuente en `.mmd` y hasta ahora las
imágenes se generaban a mano, así que se quedaron desfasadas siete meses: seguían
diciendo «Consola Sentinel» y al ERD le faltaba `login_events` entera. Con esto
se regeneran con un comando, como el resto de figuras del Capítulo IV.

Usa Playwright —ya instalado para `research/load/capture_console.py`— en vez de
`mermaid-cli`, que arrastra su propio Chromium por Puppeteer.

Uso:
    python -m research.docs.architecture.render_diagrams
    python research/docs/architecture/render_diagrams.py --solo uml-08-erd
"""

from __future__ import annotations

import argparse
import base64
import pathlib

AQUI = pathlib.Path(__file__).resolve().parent
# Fijado, no `latest`: una figura de tesis no puede cambiar de aspecto sola.
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs"

PAGINA = r"""<!doctype html>
<html><head><meta charset="utf-8">
<style>
  body {{ margin: 0; background: #ffffff; font-family: system-ui, sans-serif; }}
  #d {{ display: inline-block; padding: 16px; }}
</style>
</head><body><div id="d"></div>
<script type="module">
  import mermaid from "{cdn}";
  mermaid.initialize({{
    startOnLoad: false, theme: "base",
    themeVariables: {{
      fontFamily: "Liberation Sans, Arial, sans-serif", fontSize: "16px",
      primaryColor: "#eaf2fc", primaryBorderColor: "#2a78d6", primaryTextColor: "#0b0b0b",
      secondaryColor: "#f4f3f0", secondaryBorderColor: "#c3c2b7", secondaryTextColor: "#0b0b0b",
      tertiaryColor: "#ffffff", tertiaryBorderColor: "#c3c2b7", tertiaryTextColor: "#0b0b0b",
      lineColor: "#52514e", textColor: "#0b0b0b", mainBkg: "#eaf2fc", nodeBorder: "#2a78d6",
      clusterBkg: "#fafaf8", clusterBorder: "#c3c2b7", titleColor: "#0b0b0b",
      edgeLabelBackground: "#ffffff",
      actorBkg: "#eaf2fc", actorBorder: "#2a78d6", actorTextColor: "#0b0b0b",
      actorLineColor: "#c3c2b7",
      signalColor: "#52514e", signalTextColor: "#0b0b0b", labelBoxBkgColor: "#f4f3f0",
      labelBoxBorderColor: "#c3c2b7", labelTextColor: "#0b0b0b", loopTextColor: "#52514e",
      noteBkgColor: "#f4f3f0", noteBorderColor: "#c3c2b7", noteTextColor: "#0b0b0b",
      activationBkgColor: "#cde2fb", activationBorderColor: "#2a78d6"
    }},
    // la línea de vida no tacha el texto
    themeCSS: ".messageText, .loopText, .labelText {{ paint-order: stroke fill; " +
      "stroke: #ffffff; stroke-width: 5px; stroke-linejoin: round; }}",
    flowchart: {{
      curve: "basis", padding: 12, htmlLabels: true, nodeSpacing: 34, rankSpacing: 44
    }},
    sequence: {{
      showSequenceNumbers: false, actorMargin: 24, messageMargin: 30, wrap: true, width: 128,
      boxMargin: 8, noteMargin: 8, messageFontSize: 16, actorFontSize: 16, noteFontSize: 15
    }},
    er: {{ layoutDirection: "TB" }}
  }});
  // `atob` devuelve bytes, no texto: sin TextDecoder los acentos y las rayas
  // llegan rotos y el frontmatter YAML del .mmd falla al parsear.
  const bytes = Uint8Array.from(atob("{b64}"), (c) => c.charCodeAt(0));
  const fuente = new TextDecoder("utf-8").decode(bytes);
  const {{ svg }} = await mermaid.render("g", fuente);
  document.getElementById("d").innerHTML = svg;
  // Mermaid pone `max-width` en el SVG y el diagrama sale encogido e ilegible.
  // Se fija el tamaño natural del viewBox y se escala para que se lea impreso.
  const el = document.querySelector("#d svg");
  const [, , vw, vh] = el.getAttribute("viewBox").split(/\s+/).map(Number);
  el.style.maxWidth = "none";
  el.setAttribute("width", Math.round(vw * {zoom}));
  el.setAttribute("height", Math.round(vh * {zoom}));
  window.__listo = true;
</script></body></html>
"""


# Origen ficticio servido por `page.route`. Con `set_content` la página queda en
# `about:blank` y el navegador rechaza el `import` del módulo desde el CDN.
ORIGEN = "https://diagramas.local/"


def render(page, mmd: pathlib.Path, escala: int, zoom: float) -> tuple[int, int]:
    fuente = mmd.read_text(encoding="utf-8")
    b64 = base64.b64encode(fuente.encode("utf-8")).decode("ascii")
    html = PAGINA.format(cdn=MERMAID, b64=b64, zoom=zoom)
    page.route(ORIGEN, lambda ruta: ruta.fulfill(content_type="text/html", body=html))
    page.goto(ORIGEN, wait_until="networkidle", timeout=90_000)
    page.wait_for_function("window.__listo === true", timeout=60_000)
    page.wait_for_timeout(400)

    caja = page.locator("#d")
    # `XMLSerializer` y no `innerHTML`: los `<br/>` de las etiquetas viven dentro
    # de un `foreignObject` y al reconstruir el SVG a mano salían sin cerrar, con
    # lo que cinco de los ocho .svg quedaban mal formados.
    completo = page.evaluate("""() => {
            const s = document.querySelector('#d svg');
            s.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
            s.setAttribute('xmlns:xlink', 'http://www.w3.org/1999/xlink');
            return new XMLSerializer().serializeToString(s);
        }""")
    mmd.with_suffix(".svg").write_text(completo, encoding="utf-8")
    caja.screenshot(
        path=str(mmd.with_suffix(".png")), scale="device" if escala == 1 else "css"
    )
    caja_r = caja.bounding_box()
    return int(caja_r["width"]), int(caja_r["height"])


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Regenera los diagramas de arquitectura."
    )
    parser.add_argument("--solo", help="nombre sin extensión, p. ej. uml-08-erd")
    parser.add_argument(
        "--escala", type=int, default=2, help="factor de píxeles (nitidez)"
    )
    parser.add_argument("--zoom", type=float, default=1.6, help="tamaño del dibujo")
    args = parser.parse_args()

    fuentes = sorted(AQUI.glob("*.mmd"))
    if args.solo:
        fuentes = [f for f in fuentes if f.stem == args.solo]
        if not fuentes:
            raise SystemExit(f"no hay {args.solo}.mmd en {AQUI}")

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        navegador = pw.chromium.launch()
        ctx = navegador.new_context(device_scale_factor=args.escala)
        page = ctx.new_page()
        for mmd in fuentes:
            ancho, alto = render(page, mmd, args.escala, args.zoom)
            print(f"[diagrama] {mmd.stem:<34} {ancho}x{alto} css · x{args.escala}")
        ctx.close()
        navegador.close()

    print(f"[diagramas] {len(fuentes)} regenerados en {AQUI}")


if __name__ == "__main__":
    main()
