# -*- coding: utf-8 -*-
"""Estilo común de las figuras de la tesis (v3).

Paleta de referencia validada con dataviz/scripts/validate_palette.js sobre superficie blanca:
categórica azul-naranja-aqua (todas las comprobaciones en PASS; el aqua exige etiquetas visibles,
que las figuras incluyen) y rampa ordinal azul de un solo tono para el diagrama de fases.
Las figuras se dibujan al ancho útil de la página (6,1 pulgadas) para que el cuerpo de letra
impreso sea el declarado: 8 a 9 puntos en Liberation Sans, métrica de Arial.
"""
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.path import Path
from matplotlib.patches import PathPatch

AQUI = pathlib.Path(__file__).resolve().parent
OUT = str(AQUI)
DATA = str(AQUI.parents[3])  # raíz del repositorio
ANCHO = 6.1

AZUL, NARANJA, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
GRIS = "#898781"
BASE = "#c3c2b7"
REJILLA = "#e1e0d9"
TINTA, TINTA2 = "#0b0b0b", "#52514e"
LAVADO = "#f4f3f0"
AZ = {100: "#cde2fb", 150: "#b7d3f6", 200: "#9ec5f4", 250: "#86b6ef", 300: "#6da7ec",
      350: "#5598e7", 400: "#3987e5", 450: "#2a78d6", 500: "#256abf", 550: "#1c5cab",
      600: "#184f95", 650: "#104281", 700: "#0d366b"}


def estilo():
    plt.rcParams.update({
        "font.family": "Liberation Sans", "font.size": 8.5,
        "axes.edgecolor": BASE, "axes.linewidth": 0.8, "axes.labelcolor": TINTA,
        "axes.labelsize": 8.5, "axes.titlesize": 9, "axes.titleweight": "bold",
        "axes.titlelocation": "left", "axes.titlecolor": TINTA, "axes.titlepad": 8,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "axes.grid": False, "grid.color": REJILLA, "grid.linewidth": 0.6, "grid.linestyle": "-",
        "xtick.color": TINTA2, "ytick.color": TINTA2, "xtick.labelsize": 8, "ytick.labelsize": 8,
        "xtick.major.size": 0, "ytick.major.size": 0, "xtick.major.pad": 4, "ytick.major.pad": 4,
        "legend.frameon": False, "legend.fontsize": 8, "legend.handlelength": 2.2,
        "lines.linewidth": 1.6, "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round",
        "lines.dash_capstyle": "round",
        "savefig.dpi": 300, "figure.dpi": 100, "savefig.bbox": "tight", "savefig.pad_inches": 0.05,
        "savefig.facecolor": "white", "figure.facecolor": "white", "axes.facecolor": "white",
        "axes.unicode_minus": True,
    })


def num(v, dec):
    return ("%.*f" % (dec, v)).replace(".", ",")


def coma(dec):
    return FuncFormatter(lambda v, p: num(v, dec))


def miles():
    return FuncFormatter(lambda v, p: "{:,.0f}".format(v).replace(",", " "))


def pct(dec=0):
    return FuncFormatter(lambda v, p: num(v, dec) + " %")


def ejes(ax, rejilla="y"):
    ax.spines["left"].set_color(BASE)
    ax.spines["bottom"].set_color(BASE)
    if rejilla in ("y", "ambas"):
        ax.yaxis.grid(True)
    if rejilla in ("x", "ambas"):
        ax.xaxis.grid(True)


def panel(ax, letra, titulo):
    ax.set_title("%s) %s" % (letra, titulo), loc="left")


def _unidades_por_punto(ax):
    """Unidades de datos por punto tipográfico en x e y, con los límites ya fijados."""
    fig = ax.figure
    bb = ax.get_window_extent().transformed(fig.dpi_scale_trans.inverted())
    x0, x1 = ax.get_xlim(); y0, y1 = ax.get_ylim()
    return abs(x1 - x0) / (bb.width * 72.0), abs(y1 - y0) / (bb.height * 72.0)


def barra(ax, x, y, ancho, alto, color, horizontal=True, radio_pt=1.6, zorder=2):
    """Barra con el extremo de datos redondeado y la base recta (dataviz: marks-and-anatomy)."""
    ux, uy = _unidades_por_punto(ax)
    k = 0.5523
    if horizontal:
        rx = min(radio_pt * ux, abs(ancho) / 2.0); ry = min(radio_pt * uy, alto / 2.0)
        xa, xb, ya, yb = x, x + ancho, y, y + alto
        verts = [(xa, ya), (xb - rx, ya), (xb - rx + k * rx, ya), (xb, ya + ry - k * ry), (xb, ya + ry),
                 (xb, yb - ry), (xb, yb - ry + k * ry), (xb - rx + k * rx, yb), (xb - rx, yb),
                 (xa, yb), (xa, ya)]
    else:
        rx = min(radio_pt * ux, ancho / 2.0); ry = min(radio_pt * uy, abs(alto) / 2.0)
        xa, xb, ya, yb = x, x + ancho, y, y + alto
        verts = [(xa, ya), (xa, yb - ry), (xa, yb - ry + k * ry), (xa + rx - k * rx, yb), (xa + rx, yb),
                 (xb - rx, yb), (xb - rx + k * rx, yb), (xb, yb - ry + k * ry), (xb, yb - ry),
                 (xb, ya), (xa, ya)]
    codes = [Path.MOVETO, Path.LINETO, Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO,
             Path.CURVE4, Path.CURVE4, Path.CURVE4, Path.LINETO, Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(verts, codes), fc=color, ec="none", zorder=zorder))


def guardar(fig, nombre):
    ruta = "%s/%s" % (OUT, nombre)
    fig.savefig(ruta)
    plt.close(fig)
    return ruta
