# -*- coding: utf-8 -*-
"""Re-renderiza los ocho diagramas Mermaid del repositorio con el tema de la tesis (v3).

Lee los .mmd tal como están en research/docs/architecture, solo retira el título del encabezado
(la tesis lo lleva en el epígrafe de la figura) y aplica una paleta común: azul de la serie 1 para
los elementos del sistema, grises para el resto y Liberation Sans, métrica de Arial.
"""
import base64
import pathlib
import re

from playwright.sync_api import sync_playwright

AQUI = pathlib.Path(__file__).resolve().parent
SRC = AQUI.parents[1] / "architecture"
OUT = AQUI
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js"

TEMA = {
    "fontFamily": "Liberation Sans, Arial, sans-serif", "fontSize": "16px",
    "primaryColor": "#eaf2fc", "primaryBorderColor": "#2a78d6", "primaryTextColor": "#0b0b0b",
    "secondaryColor": "#f4f3f0", "secondaryBorderColor": "#c3c2b7", "secondaryTextColor": "#0b0b0b",
    "tertiaryColor": "#ffffff", "tertiaryBorderColor": "#c3c2b7", "tertiaryTextColor": "#0b0b0b",
    "lineColor": "#52514e", "textColor": "#0b0b0b", "mainBkg": "#eaf2fc", "nodeBorder": "#2a78d6",
    "clusterBkg": "#fafaf8", "clusterBorder": "#c3c2b7", "titleColor": "#0b0b0b",
    "edgeLabelBackground": "#ffffff",
    "actorBkg": "#eaf2fc", "actorBorder": "#2a78d6", "actorTextColor": "#0b0b0b", "actorLineColor": "#c3c2b7",
    "signalColor": "#52514e", "signalTextColor": "#0b0b0b", "labelBoxBkgColor": "#f4f3f0",
    "labelBoxBorderColor": "#c3c2b7", "labelTextColor": "#0b0b0b", "loopTextColor": "#52514e",
    "noteBkgColor": "#f4f3f0", "noteBorderColor": "#c3c2b7", "noteTextColor": "#0b0b0b",
    "activationBkgColor": "#cde2fb", "activationBorderColor": "#2a78d6", "sequenceNumberColor": "#ffffff",
}

PAGINA = """<!doctype html><html><head><meta charset="utf-8"><style>
body{margin:0;background:#ffffff;font-family:'Liberation Sans',Arial,sans-serif}
#d{display:inline-block;padding:12px}
</style></head><body><div id="d"></div></body></html>"""


def fuente_sin_titulo(texto):
    texto = re.sub(r"\A---\s*\n.*?\n---\s*\n", "", texto, count=1, flags=re.S)
    # Coherencia con la tesis: la encuesta es confidencial y usa identificadores correlativos
    texto = texto.replace("identificador anonimizado", "identificador correlativo")
    # Sin numeración automática de pasos: con las etiquetas ajustadas a varias líneas, los círculos
    # numerados de Mermaid tapan la última línea del mensaje; el orden ya lo da la lectura vertical.
    texto = re.sub(r"(?m)^\s*autonumber\s*$\n?", "", texto)
    # espacio de millar de la tesis, sin corte de línea entre los grupos ni antes del signo %
    texto = texto.replace("sobre 2000 eventos", "sobre 2\u00a0000 eventos")
    texto = re.sub(r"(?<=\d) (?=%)", "\u00a0", texto)
    # Mermaid 11 interpreta la URL de la etiqueta como enlace Markdown y escribe «Unsupported markdown:
    # link»; con la entidad #58; los dos puntos se muestran literales.
    return texto.replace("http://mlflow:5000", "http#58;//mlflow#58;5000")


def render(page, mmd, zoom):
    fuente = fuente_sin_titulo(mmd.read_text(encoding="utf-8"))
    b64 = base64.b64encode(fuente.encode("utf-8")).decode("ascii")
    page.set_content(PAGINA)
    page.add_script_tag(url=MERMAID)
    page.evaluate("""async ([b64, tema, zoom]) => {
        mermaid.initialize({startOnLoad: false, theme: 'base', themeVariables: tema,
                            // halo blanco bajo el texto de los mensajes: la línea de vida no lo atraviesa
                            themeCSS: '.messageText, .loopText, .labelText { paint-order: stroke fill; ' +
                                      'stroke: #ffffff; stroke-width: 5px; stroke-linejoin: round; }',
                            flowchart: {curve: 'basis', padding: 12, htmlLabels: true, nodeSpacing: 34, rankSpacing: 44},
                            sequence: {showSequenceNumbers: false, actorMargin: 24, messageMargin: 30, wrap: true, width: 128,
                                       boxMargin: 8, noteMargin: 8, messageFontSize: 16, actorFontSize: 16,
                                       noteFontSize: 15},
                            er: {layoutDirection: 'TB'}});
        const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
        const fuente = new TextDecoder('utf-8').decode(bytes);
        const {svg} = await mermaid.render('g', fuente);
        document.getElementById('d').innerHTML = svg;
        const el = document.querySelector('#d svg');
        const [, , vw, vh] = el.getAttribute('viewBox').split(/\\s+/).map(Number);
        el.style.maxWidth = 'none';
        el.setAttribute('width', Math.round(vw * zoom));
        el.setAttribute('height', Math.round(vh * zoom));
    }""", [b64, TEMA, zoom])
    page.wait_for_timeout(300)
    destino = OUT / (mmd.stem + ".png")
    page.locator("#d").screenshot(path=str(destino))
    return destino


ANCHO_IN = {"c4-01-contexto": 4.6, "c4-02-contenedores": 5.4, "c4-03-componentes-api": 6.1,
            "uml-04-casos-de-uso": 5.6, "uml-05-secuencia-scoring": 6.1, "uml-06-secuencia-loop-adaptativo": 6.1,
            "uml-07-despliegue": 5.4, "uml-08-erd": 4.9}


def ajustar(ruta, max_h=7.2, ppp=400):
    from PIL import Image
    im = Image.open(ruta).convert("RGB")
    ancho = ANCHO_IN[ruta.stem]
    if ancho * im.height / im.width > max_h:
        ancho = max_h * im.width / im.height
    objetivo = int(round(ancho * ppp))
    if im.width > objetivo:
        im = im.resize((objetivo, int(round(im.height * objetivo / im.width))), Image.LANCZOS)
    im.save(ruta, dpi=(ppp, ppp), optimize=True)
    return im.size


if __name__ == "__main__":
    with sync_playwright() as pw:
        nav = pw.chromium.launch()
        ctx = nav.new_context(device_scale_factor=2.5)
        page = ctx.new_page()
        for mmd in sorted(SRC.glob("*.mmd")):
            r = render(page, mmd, 1.25)
            print(r.name, ajustar(r))
        nav.close()
