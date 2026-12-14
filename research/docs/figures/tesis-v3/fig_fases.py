# -*- coding: utf-8 -*-
"""Figura de las cuatro fases del desarrollo (v3): rampa ordinal azul validada, tarjetas con las
fases de CRISP-DM, el entregable y los objetivos, y el ciclo de MLOps en un canal propio."""
import os
import sys
import textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.path import Path
from matplotlib.patches import PathPatch
from estilo import estilo, guardar, ANCHO, AZ, TINTA, TINTA2, BASE

estilo()
FASES = [
    ("Fase 01", "Preparación de los datos y diseño de la arquitectura", "OE1",
     "Comprensión del negocio, comprensión de los datos y preparación de los datos",
     "Conjunto preparado sin fuga, arquitectura documentada con C4 y UML y protocolo experimental fijado"),
    ("Fase 02", "Entrenamiento de los modelos base", "OE1 · OE2", "Modelado",
     "Grupo de control entrenado y ajustado (XGBoost, LSTM y Autoencoder) y modelo servido seleccionado"),
    ("Fase 03", "Capa adaptativa y prototipo desplegable", "OE2 · OE3",
     "Despliegue, extendida con prácticas de MLOps",
     "Bucle de monitoreo, reentrenamiento y promoción, y prototipo contenedorizado con API, consola y persistencia"),
    ("Fase 04", "Evaluación del desempeño y de la toma de decisiones", "OE1 a OE4", "Evaluación",
     "Indicadores de las seis dimensiones medidos, cuestionario aplicado e hipótesis contrastadas"),
]
RELLENO = [AZ[250], AZ[350], AZ[450], AZ[550]]
TEXTO = [TINTA, TINTA, "white", "white"]

H, G = 11.0, 2.6          # alto de cada fila y separación (décimas de pulgada)
ALTO = 4 * H + 3 * G + 0.6
fig = plt.figure(figsize=(ANCHO, ALTO / 10.0))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 61); ax.set_ylim(0, ALTO); ax.axis("off")

XB, WB = 0.3, 15.2         # bloque de la fase
XC, WC = 16.6, 38.6        # tarjeta de contenido
centros = []
for i, (fase, nombre, oe, crisp, ent) in enumerate(FASES):
    y = ALTO - 0.3 - (i + 1) * H - i * G
    centros.append(y + H / 2.0)
    ax.add_patch(FancyBboxPatch((XB, y), WB, H, boxstyle="round,pad=0,rounding_size=0.9",
                                fc=RELLENO[i], ec="none"))
    ax.text(XB + 1.1, y + H - 1.6, fase, ha="left", va="top", fontsize=11, fontweight="bold",
            color=TEXTO[i])
    ax.text(XB + 1.1, y + H - 4.4, textwrap.fill(nombre, 24), ha="left", va="top", fontsize=8.2,
            color=TEXTO[i], linespacing=1.25)
    ax.add_patch(FancyBboxPatch((XC, y), WC, H, boxstyle="round,pad=0,rounding_size=0.9",
                                fc="white", ec=BASE, lw=0.8))
    ax.text(XC + 1.2, y + H - 1.2, "FASES DE CRISP-DM", ha="left", va="top", fontsize=6.6,
            fontweight="bold", color=TINTA2)
    t_crisp = textwrap.fill(crisp, 62)
    ax.text(XC + 1.2, y + H - 2.7, t_crisp, ha="left", va="top", fontsize=8,
            color=TINTA, linespacing=1.2)
    y_ent = y + H - 2.7 - 1.45 * (t_crisp.count("\n") + 1) - 1.1
    ax.text(XC + 1.2, y_ent, "ENTREGABLE", ha="left", va="top", fontsize=6.6, fontweight="bold",
            color=TINTA2)
    ax.text(XC + 1.2, y_ent - 1.5, textwrap.fill(ent, 62), ha="left", va="top", fontsize=8,
            color=TINTA, linespacing=1.2)
    # chip de objetivos
    wchip = 1.15 + 0.62 * len(oe)
    ax.add_patch(FancyBboxPatch((XC + WC - wchip - 1.0, y + H - 2.55), wchip, 1.75,
                                boxstyle="round,pad=0,rounding_size=0.85", fc=AZ[100], ec="none"))
    ax.text(XC + WC - 1.0 - wchip / 2.0, y + H - 1.67, oe, ha="center", va="center", fontsize=7.2,
            fontweight="bold", color=TINTA)
    if i < 3:
        ax.add_patch(FancyArrowPatch((XC + WC / 2.0, y - 0.15), (XC + WC / 2.0, y - G + 0.15),
                                     arrowstyle="-|>", mutation_scale=9, color=TINTA2, lw=1.0))

# Ciclo de MLOps: de la Fase 04 a la Fase 03 por el canal derecho
c3, c4 = centros[2], centros[3]
xr, xg = XC + WC, XC + WC + 2.6
verts = [(xr + 0.15, c4), (xg - 0.8, c4), (xg, c4), (xg, c4 + 0.8), (xg, c3 - 0.8), (xg, c3),
         (xg - 0.8, c3), (xr + 0.9, c3)]
codes = [Path.MOVETO, Path.LINETO, Path.CURVE3, Path.CURVE3, Path.LINETO, Path.CURVE3, Path.CURVE3,
         Path.LINETO]
ax.add_patch(PathPatch(Path(verts, codes), fc="none", ec=AZ[550], lw=1.2, ls=(0, (4, 2))))
ax.add_patch(FancyArrowPatch((xr + 1.2, c3), (xr + 0.1, c3), arrowstyle="-|>", mutation_scale=9,
                             color=AZ[550], lw=1.2))
ax.text(xg + 1.5, (c3 + c4) / 2.0, "Ciclo de MLOps", rotation=90,
        ha="center", va="center", fontsize=7.6, color=TINTA, fontweight="bold")
print(guardar(fig, "fig-fases-metodologia.png"))
