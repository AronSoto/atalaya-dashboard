# -*- coding: utf-8 -*-
"""Proceso de decisión actual y propuesto (v3): misma paleta que las figuras de datos; los colores de
estado (permitir, verificar, bloquear) acompañan siempre a su etiqueta, como en la consola."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle
from estilo import estilo, guardar, ANCHO, AZ, TINTA, TINTA2, BASE, REJILLA

estilo()
BUENO, AVISO, CRITICO = "#0ca30c", "#fab219", "#d03b3b"

W, HT = 61.0, 37.6   # décimas de pulgada
fig = plt.figure(figsize=(ANCHO, HT / 10.0))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, W); ax.set_ylim(0, HT); ax.axis("off")


def caja(x, y, w, h, texto, fc="white", ec=BASE, tc=TINTA, fs=7.6, bold=False, lw=0.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.8", fc=fc, ec=ec, lw=lw))
    ax.text(x + w / 2.0, y + h / 2.0, texto, ha="center", va="center", fontsize=fs, color=tc,
            fontweight="bold" if bold else "normal", linespacing=1.25)


def flecha(x1, y1, x2, y2, color=TINTA2, rad=0.0, lw=0.9, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=8, color=color, lw=lw,
                                 ls=ls, connectionstyle="arc3,rad=%s" % rad, shrinkA=0, shrinkB=0))


# ---------------------------------------------------------------- proceso actual
ax.text(0.3, HT - 1.0, "Proceso actual", ha="left", va="top", fontsize=9, fontweight="bold", color=TINTA)
y0, h0 = HT - 9.6, 5.6
cajas = [("Inicio de sesión\ndel usuario", 9.8), ("Reglas fijas\n(umbrales estáticos)", 11.2),
         ("Alerta sin\nexplicación", 9.6), ("El administrador\nreconstruye\nel motivo", 10.8),
         ("Decisión sin\ntrazabilidad\nde la base", 10.8)]
gap = (W - 0.6 - sum(w for _, w in cajas)) / (len(cajas) - 1)
x = 0.3
for i, (t, w) in enumerate(cajas):
    caja(x, y0, w, h0, t)
    if i < len(cajas) - 1:
        flecha(x + w + 0.35, y0 + h0 / 2.0, x + w + gap - 0.35, y0 + h0 / 2.0)
    x += w + gap
ax.text(0.3 + 9.8 + gap + 11.2 / 2.0, y0 - 0.9, "Nada advierte cuando la regla deja de funcionar",
        ha="center", va="top", fontsize=7.2, color=TINTA2, style="italic")
ax.plot([0.3, W - 0.3], [y0 - 3.6, y0 - 3.6], color=REJILLA, lw=0.8)

# ---------------------------------------------------------------- proceso propuesto
ax.text(0.3, y0 - 4.6, "Proceso propuesto con Atalaya", ha="left", va="top", fontsize=9, fontweight="bold",
        color=TINTA)
y1, h1 = 11.0, 7.6
xs = {"ini": (0.3, 8.2), "ind": (10.2, 12.0), "ban": (24.0, 10.6), "rep": (36.4, 11.4), "dec": (49.6, 11.1)}
caja(*xs["ini"][:1], y1, xs["ini"][1], h1, "Inicio de sesión\ndel usuario")
caja(xs["ind"][0], y1, xs["ind"][1], h1, "Índice de riesgo\nen línea y\nexplicación SHAP", fc=AZ[100], ec=AZ[450])
# bandas con su color de estado y su etiqueta
xb, wb = xs["ban"]
hb = (h1 - 0.8) / 3.0
for k, (etq, col) in enumerate((("Permitir", BUENO), ("Verificar con MFA", AVISO), ("Bloquear", CRITICO))):
    yb = y1 + h1 - (k + 1) * hb - k * 0.4
    ax.add_patch(FancyBboxPatch((xb, yb), wb, hb, boxstyle="round,pad=0,rounding_size=0.6", fc="white",
                                ec=BASE, lw=0.8))
    ax.add_patch(Circle((xb + 1.1, yb + hb / 2.0), 0.42, fc=col, ec="none"))
    ax.text(xb + 2.0, yb + hb / 2.0, etq, ha="left", va="center", fontsize=7.2, color=TINTA)
ax.text(xb + wb / 2.0, y1 - 0.7, "Banda según el punto\nde operación", ha="center", va="top", fontsize=6.8,
        color=TINTA2, linespacing=1.15)
caja(xs["rep"][0], y1, xs["rep"][1], h1, "Reporte con la\nexplicación congelada\ny el contenido\nde su banda",
     ec=AZ[450])
caja(xs["dec"][0], y1, xs["dec"][1], h1, "Decisión del\nadministrador\ncon trazabilidad", fc=AZ[550], ec=AZ[550],
     tc="white", bold=True)
cy = y1 + h1 / 2.0
flecha(xs["ini"][0] + xs["ini"][1] + 0.35, cy, xs["ind"][0] - 0.35, cy)
flecha(xs["ind"][0] + xs["ind"][1] + 0.35, cy, xb - 0.35, cy)
flecha(xb + wb + 0.35, cy, xs["rep"][0] - 0.35, cy)
flecha(xs["rep"][0] + xs["rep"][1] + 0.35, cy, xs["dec"][0] - 0.35, cy)

# fases de Simon sobre las cajas
def llave(x1, x2, y, texto):
    ax.plot([x1, x1, x2, x2], [y - 0.7, y, y, y - 0.7], color=TINTA2, lw=0.8)
    ax.text((x1 + x2) / 2.0, y + 0.5, texto, ha="center", va="bottom", fontsize=7.2, color=TINTA)
yl = y1 + h1 + 1.4
llave(xs["ind"][0], xb + wb, yl, "Inteligencia (automatizada)")
llave(xs["rep"][0], xs["rep"][0] + xs["rep"][1], yl, "Diseño (apoyado)")
llave(xs["dec"][0], xs["dec"][0] + xs["dec"][1], yl, "Elección (humana)")

# bucle adaptativo MAPE-K
yb0, hb0 = 0.4, 5.6
caja(17.5, yb0, 31.0, hb0, "Etiqueta del caso, monitor ADWIN sobre el error,\nretador entrenado con la retroalimentación y\npromoción solo si supera al campeón",
     ec=AZ[450], fs=7.3)
flecha(xs["dec"][0] + xs["dec"][1] / 2.0, y1 - 0.3, 48.9, yb0 + hb0 / 2.0, color=AZ[550], rad=-0.35, lw=1.1)
flecha(17.1, yb0 + hb0 / 2.0, xs["ind"][0] + xs["ind"][1] / 2.0, y1 - 0.3, color=AZ[550], rad=-0.35, lw=1.1)
ax.text(0.3, yb0 + hb0 / 2.0 + 1.25, "Bucle MAPE-K", ha="left", va="bottom", fontsize=7.4, color=TINTA,
        fontweight="bold")
ax.text(0.3, yb0 + hb0 / 2.0 + 0.95, "El sistema vigila\nsu desempeño y\nse reentrena", ha="left", va="top",
        fontsize=7.0, color=TINTA2, linespacing=1.2)
print(guardar(fig, "fig-proceso-actual-propuesto.png"))
