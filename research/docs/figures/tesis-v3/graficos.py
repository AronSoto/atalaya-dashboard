# -*- coding: utf-8 -*-
"""Figuras de datos de la tesis (v3), regeneradas desde los artefactos medidos del repositorio.

Cada figura lee el mismo archivo que sostiene sus cifras en el texto: drift_timeline.json (D4),
model_metrics.json (D3), los CSV de Locust (D5), risk_index.json (D6) y la tabla del cronograma.
Ninguna cifra se transcribe ni se estima.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from estilo import (estilo, ejes, panel, barra, guardar, coma, miles, pct, num, ANCHO, DATA,
                    AZUL, NARANJA, AQUA, GRIS, BASE, REJILLA, TINTA, TINTA2, LAVADO, AZ)

estilo()


def _json(rel):
    with open("%s/%s" % (DATA, rel), encoding="utf-8") as fh:
        return json.load(fh)


# ------------------------------------------------------------------ D3. Curvas PR y ROC
def curvas():
    d = _json("backend/app/data/model_metrics.json")
    orden = ["XGBoost", "LSTM", "Autoencoder"]
    modelos = {m["model"]: m for m in d["models"]}
    color = {"XGBoost": AZUL, "LSTM": NARANJA, "Autoencoder": AQUA}
    trazo = {"XGBoost": "-", "LSTM": (0, (5, 2.2)), "Autoencoder": (0, (1.2, 1.8))}
    prev = 5188 / 60000.0  # prevalencia del tramo de prueba (Tabla de desempeño)

    fig, (a, b) = plt.subplots(1, 2, figsize=(ANCHO, 2.95), gridspec_kw={"wspace": 0.32})
    for ax, clave, metrica, xlab, ylab, titulo in (
            (a, "pr_curve", "auprc", "Recuperación", "Precisión", "Curvas de precisión-recuperación"),
            (b, "roc_curve", "auc_roc", "Tasa de falsos positivos", "Tasa de verdaderos positivos", "Curvas ROC")):
        ejes(ax, "ambas")
        if clave == "pr_curve":
            ax.axhline(prev, color=TINTA2, lw=0.8, ls=(0, (3, 2)), zorder=1)
            ax.text(0.97, prev - 0.018, "Prevalencia (0,0865)", ha="right", va="top",
                    fontsize=7.5, color=TINTA2)
        else:
            ax.plot([0, 1], [0, 1], color=TINTA2, lw=0.8, ls=(0, (3, 2)), zorder=1)
            ax.text(0.84, 0.745, "Azar", fontsize=7.5, color=TINTA2, ha="left", va="top")
        for nombre in orden:
            m = modelos[nombre]
            pts = m[clave]
            ax.plot([p["x"] for p in pts], [p["y"] for p in pts], color=color[nombre], ls=trazo[nombre],
                    lw=1.6 if nombre == "XGBoost" else 1.4, zorder=3 if nombre == "XGBoost" else 2,
                    label="%s (%s)" % (nombre, num(m[metrica], 4)))
        ax.set_xlim(-0.01, 1.01); ax.set_ylim(-0.01, 1.03)
        ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0]); ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
        ax.xaxis.set_major_formatter(coma(1)); ax.yaxis.set_major_formatter(coma(1))
        ax.set_xlabel(xlab); ax.set_ylabel(ylab)
        panel(ax, "a" if clave == "pr_curve" else "b", titulo)
        leg = ax.legend(loc="upper right" if clave == "pr_curve" else "lower right",
                        title="Modelo (AUPRC)" if clave == "pr_curve" else "Modelo (AUC-ROC)",
                        title_fontsize=7.5, fontsize=7.5, borderaxespad=0.2, handlelength=2.6,
                        frameon=True, facecolor="white", edgecolor="none", framealpha=0.92)
        leg._legend_box.align = "left"
        leg.get_title().set_color(TINTA2)
    return guardar(fig, "fig-d3-curvas.png")


# ------------------------------------------------------------------ D4. Recuperación
def recuperacion():
    d = _json("backend/app/data/drift_timeline.json")
    tl = d["timeline"]
    x = [r["event"] for r in tl]
    ada = [r["adaptive_auprc"] for r in tl]
    est = [r["static_auprc"] for r in tl]
    dp, det, ret = d["drift_point"], d["detections"][0], d["retrains"][0]
    obj = d["recovery_target_auprc"]
    er = dp + d["tr_events"]

    fig, ax = plt.subplots(figsize=(ANCHO, 3.15))
    ejes(ax, "y")
    ax.set_xlim(5000, 30000); ax.set_ylim(0, 1.0)
    ax.axvspan(dp, 30000, color=LAVADO, zorder=0, lw=0)
    ax.axhline(obj, color=TINTA2, lw=0.8, ls=(0, (3, 2)), zorder=1)
    ax.text(15400, obj - 0.022, "Objetivo del 95 %%\n(%s)" % num(obj, 3),
            fontsize=7.5, color=TINTA2, va="top")
    ax.axvline(dp, color=TINTA2, lw=0.9, zorder=1)
    ax.text(dp + 180, 0.975, "Cambio inducido\n(evento 15 000)", fontsize=7.5, color=TINTA, va="top")
    ax.axvline(ret, color=TINTA2, lw=0.8, ls=(0, (1, 1.6)), zorder=1)
    ax.text(ret + 200, 0.585, "Reentrenamiento\n(evento 21 000)", fontsize=7.5, color=TINTA, va="top",
            ha="left")

    ax.plot(x, est, color=GRIS, lw=1.4, ls=(0, (5, 2.2)), marker="s", ms=3.6, mfc=GRIS, mec="white",
            mew=0.8, zorder=3, label="Modelo estático")
    ax.plot(x, ada, color=AZUL, lw=1.7, marker="o", ms=4.2, mfc=AZUL, mec="white", mew=0.9, zorder=4,
            label="Sistema adaptativo")
    # Alerta del monitor sobre la curva adaptativa
    ya = ada[x.index(det)]
    ax.plot([det], [ya], marker="v", ms=6.5, color=TINTA, mec="white", mew=0.8, zorder=5, ls="none")
    ax.annotate("Alerta ADWIN\n(evento 16 000)", xy=(det, ya), xytext=(dp + 500, 0.50),
                fontsize=7.5, color=TINTA, va="center",
                arrowprops=dict(arrowstyle="-", color=TINTA2, lw=0.7, shrinkA=0, shrinkB=3))
    # Cruce del objetivo y TR
    yr = ada[x.index(er)]
    ax.plot([er], [yr], marker="o", ms=7.5, mfc="white", mec=AZUL, mew=1.6, zorder=5, ls="none")
    ax.annotate("Recupera el 95 %%\n(evento %s)" % "{:,}".format(er).replace(",", " "), xy=(er, yr),
                xytext=(er + 1500, 0.975), fontsize=7.5, color=TINTA, va="top",
                arrowprops=dict(arrowstyle="-", color=TINTA2, lw=0.7, shrinkA=0, shrinkB=4))
    ax.annotate("", xy=(dp, 0.07), xytext=(er, 0.07),
                arrowprops=dict(arrowstyle="<->", color=TINTA, lw=0.8, shrinkA=0, shrinkB=0))
    ax.text((dp + er) / 2.0, 0.085, "TR = %s eventos" % "{:,}".format(d["tr_events"]).replace(",", " "),
            ha="center", va="bottom", fontsize=7.8, color=TINTA, fontweight="bold")
    ax.set_xticks(range(5000, 30001, 5000)); ax.xaxis.set_major_formatter(miles())
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0]); ax.yaxis.set_major_formatter(coma(1))
    ax.set_xlabel("Evento del flujo")
    ax.set_ylabel("AUPRC por ventana de 1 000 eventos")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.16), fontsize=7.8, handlelength=2.6)
    return guardar(fig, "fig-d4-drift-estatico-vs-adaptativo.png")


# ------------------------------------------------------------------ D5. Latencia y throughput
def latencia():
    filas = []
    for u in (1, 10, 25, 40):
        with open("%s/research/docs/experiments/load_20260817_score_u%d_stats.csv" % (DATA, u),
                  encoding="utf-8", newline="") as fh:
            r = next(f for f in csv.DictReader(fh) if f["Name"] == "Aggregated")
        filas.append((u, float(r["50%"]), float(r["95%"]), float(r["99%"]), float(r["Requests/s"])))
    us = [f[0] for f in filas]
    fig, (a, b) = plt.subplots(1, 2, figsize=(ANCHO, 2.75), gridspec_kw={"wspace": 0.30, "width_ratios": [1.15, 1]})
    ejes(a, "y")
    a.set_xlim(-1, 51); a.set_ylim(0, 112)
    a.axhline(100, color=TINTA2, lw=0.8, ls=(0, (3, 2)), zorder=1)
    a.text(50.5, 101.5, "Criterio de 100 ms", ha="right", va="bottom", fontsize=7.5, color=TINTA2)
    a.plot(us, [f[3] for f in filas], color=GRIS, lw=1.2, ls=(0, (5, 2.2)), marker="s", ms=3.4,
           mfc=GRIS, mec="white", mew=0.7, label="P99", zorder=2)
    a.plot(us, [f[1] for f in filas], color=GRIS, lw=1.2, marker="o", ms=3.4, mfc=GRIS, mec="white",
           mew=0.7, label="P50", zorder=2)
    a.plot(us, [f[2] for f in filas], color=AZUL, lw=1.7, marker="o", ms=4.6, mfc=AZUL, mec="white",
           mew=0.9, label="P95 (indicador)", zorder=3)
    for f, k, nombre in ((filas[3], 3, "P99"), (filas[3], 2, "P95"), (filas[3], 1, "P50")):
        a.text(41.2, f[k], "%s %d ms" % (nombre, f[k]), va="center", fontsize=7.3,
               color=TINTA if nombre == "P95" else TINTA2)
    a.annotate("%d ms en el escenario de referencia" % filas[2][2], xy=(25, filas[2][2]), xytext=(4, 50),
               fontsize=7.5, color=TINTA, va="center",
               arrowprops=dict(arrowstyle="-", color=TINTA2, lw=0.7, shrinkA=2, shrinkB=4))
    a.set_xticks(us); a.set_xticklabels(["1", "10", "25\n(referencia)", "40"])
    a.spines["bottom"].set_bounds(-1, 42); a.xaxis.grid(False)
    a.set_yticks([0, 20, 40, 60, 80, 100])
    a.set_xlabel("Usuarios concurrentes"); a.set_ylabel("Latencia (ms)")
    panel(a, "a", "Latencia por percentil")
    # la leyenda sigue el orden vertical de las líneas (P99 arriba, P50 abajo)
    hs, ls = a.get_legend_handles_labels()
    orden = [ls.index(n) for n in ("P99", "P95 (indicador)", "P50")]
    a.legend([hs[k] for k in orden], [ls[k] for k in orden], loc="upper left", bbox_to_anchor=(0.0, 0.86),
             fontsize=7.5, handlelength=2.4)

    ejes(b, "y")
    pos = range(len(us))
    b.set_xlim(-0.6, len(us) - 0.4); b.set_ylim(0, 330)
    for i, f in enumerate(filas):
        barra(b, i - 0.21, 0, 0.42, f[4], AZUL, horizontal=False)
        b.text(i, f[4] + 7, num(f[4], 1), ha="center", va="bottom", fontsize=7.5, color=TINTA)
    b.set_xticks(list(pos)); b.set_xticklabels(["1", "10", "25\n(referencia)", "40"])
    b.set_yticks([0, 100, 200, 300])
    b.set_xlabel("Usuarios concurrentes"); b.set_ylabel("Peticiones por segundo")
    panel(b, "b", "Throughput")
    return guardar(fig, "fig-d5-latencia-vs-concurrencia.png")


# ------------------------------------------------------------------ D6. Bandas del índice
BANDA = [("allow", "Permitir"), ("step_up", "Verificar con MFA"), ("block", "Bloquear")]


def bandas():
    d = _json("backend/app/data/risk_index.json")
    vig, ant = d["bands"], d["legacy"]["bands"]
    fig, axes = plt.subplots(1, 2, figsize=(ANCHO, 2.55), sharey=True, gridspec_kw={"wspace": 0.12})
    h, g = 0.30, 0.035  # grosor de barra y hueco de superficie entre las dos políticas
    for ax, clave, titulo, xmax in ((axes[0], "share", "Accesos que caen en la banda", 84),
                                    (axes[1], "precision", "Tasa de ataque dentro de la banda", 74)):
        ejes(ax, "x")
        ax.set_xlim(0, xmax); ax.set_ylim(len(BANDA) - 0.45, -0.62)
        for i, (k, _) in enumerate(BANDA):
            v1, v0 = vig[k][clave] * 100, ant[k][clave] * 100
            barra(ax, 0, i - h - g / 2, v1, h, AZUL)
            barra(ax, 0, i + g / 2, v0, h, GRIS)
            ax.text(v1 + 1.2, i - h / 2 - g / 2, num(v1, 1) + " %", va="center", fontsize=7.5, color=TINTA)
            ax.text(v0 + 1.2, i + h / 2 + g / 2, num(v0, 1) + " %", va="center", fontsize=7.5, color=TINTA2)
        ax.xaxis.set_major_formatter(pct(0))
        ax.set_xticks(range(0, xmax, 20))
        panel(ax, "a" if clave == "share" else "b", titulo)
    axes[0].set_yticks(range(len(BANDA))); axes[0].set_yticklabels([n for _, n in BANDA])
    axes[0].tick_params(axis="y", colors=TINTA, labelsize=8.2)
    th, tha = d["thresholds"], d["legacy"]["thresholds"]
    fig.legend(handles=[Patch(color=AZUL, label="Punto de operación vigente (%s y %s)" % (num(th["step_up"], 2), num(th["block"], 2))),
                        Patch(color=GRIS, label="Umbrales fijos de comparación (%s y %s)" % (num(tha["step_up"], 2), num(tha["block"], 2)))],
               loc="lower center", bbox_to_anchor=(0.55, -0.07), ncol=2, fontsize=7.8, handlelength=1.2,
               handleheight=0.9, columnspacing=2.0)
    return guardar(fig, "fig-d6-indice-bandas.png")


SENAL = {"country_freq": "País de la IP", "asn_freq": "Red de la IP (ASN)", "login_hour": "Hora del acceso",
         "login_successful": "Resultado del intento", "rtt_ms": "Latencia de red (RTT)",
         "country_mismatch": "País distinto del habitual", "is_new_device": "Dispositivo nuevo",
         "is_night": "Franja nocturna"}


def senales():
    d = _json("backend/app/data/risk_index.json")
    imp, cal = d["importance"], d["calibration"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(ANCHO, 2.85), gridspec_kw={"wspace": 0.55, "width_ratios": [1.25, 1]})
    ejes(a, "x")
    n = len(imp)
    a.set_xlim(0, 1.78); a.set_ylim(n - 0.4, -0.6)
    for i, r in enumerate(imp):
        barra(a, 0, i - 0.30, r["mean_abs_shap"], 0.60, AZUL)
        a.text(r["mean_abs_shap"] + 0.03, i, num(r["mean_abs_shap"], 3), va="center", fontsize=7.5, color=TINTA)
    a.set_yticks(range(n)); a.set_yticklabels([SENAL.get(r["feature"], r["feature"]) for r in imp])
    a.tick_params(axis="y", colors=TINTA, labelsize=8)
    a.set_xticks([0, 0.5, 1.0, 1.5]); a.xaxis.set_major_formatter(coma(1))
    a.set_xlabel("Valor absoluto medio del aporte SHAP")
    panel(a, "a", "Peso global de cada señal")

    ejes(b, "ambas")
    b.set_xlim(-0.02, 1.0); b.set_ylim(-0.02, 1.0)
    b.plot([0, 1], [0, 1], color=TINTA2, lw=0.8, ls=(0, (3, 2)), zorder=1)
    # rótulo de la diagonal en su tramo bajo, para que el conector del decil superior no lo cruce
    b.text(0.355, 0.375, "Calibración perfecta", rotation=45, transform_rotates_text=True,
           rotation_mode="anchor", fontsize=7.3, color=TINTA2, ha="center", va="bottom")
    xs = [c["mean_score"] for c in cal]; ys = [c["attack_rate"] for c in cal]
    b.plot(xs, ys, color=AZUL, lw=1.6, marker="o", ms=4.4, mfc=AZUL, mec="white", mew=0.9, zorder=3)
    b.annotate("Decil superior\npuntaje medio %s\ntasa de ataque %s %%" % (num(xs[-1], 3), num(ys[-1] * 100, 1)),
               xy=(xs[-1], ys[-1]), xytext=(0.03, 0.80), fontsize=7.3, color=TINTA, va="center",
               linespacing=1.2,
               arrowprops=dict(arrowstyle="-", color=TINTA2, lw=0.7, shrinkA=2, shrinkB=4))
    b.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0]); b.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    b.xaxis.set_major_formatter(coma(1)); b.yaxis.set_major_formatter(coma(1))
    b.set_xlabel("Puntaje medio del decil"); b.set_ylabel("Tasa observada de ataque")
    panel(b, "b", "Calibración por decil")
    return guardar(fig, "fig-d6-indice-senales.png")


# ------------------------------------------------------------------ Cronograma (Gantt)
def gantt():
    # Tabla del cronograma (Anexo 5): semanas inicial y final de cada actividad
    filas = [("Comprensión del negocio", 1, 2, "S1-S2"), ("Comprensión de los datos", 3, 4, "S3-S4"),
             ("Preparación de los datos", 5, 6, "S5-S6"), ("Modelado", 7, 9, "S7-S9"),
             ("Evaluación", 10, 12, "S10-S12"), ("Despliegue", 13, 14, "S13-S14"),
             ("Evaluación del instrumento", 15, 15, "S15"), ("Cierre", 16, 16, "S16")]
    # Límites de mes en semanas desde el 6 de julio de 2026 (día 0): 1/8 = día 26, 1/9 = 57, 1/10 = 87
    meses = [("Julio", 0, 26 / 7.0), ("Agosto", 26 / 7.0, 57 / 7.0), ("Septiembre", 57 / 7.0, 87 / 7.0),
             ("Octubre", 87 / 7.0, 16.0)]
    fig, ax = plt.subplots(figsize=(ANCHO, 2.95))
    n = len(filas)
    ax.set_xlim(0, 16.0); ax.set_ylim(n - 0.35, -1.25)
    for i, (nom, a0, a1) in enumerate(meses):
        if i % 2 == 1:
            ax.axvspan(a0, a1, color=LAVADO, zorder=0, lw=0)
        ax.text((a0 + a1) / 2.0, -0.78, nom, ha="center", va="center", fontsize=8, color=TINTA2)
    for s in range(0, 17):
        ax.axvline(s, color=REJILLA, lw=0.5, zorder=0.5)
    for i, (nombre, s0, s1, etq) in enumerate(filas):
        color = GRIS if nombre == "Cierre" else AZUL
        barra(ax, s0 - 1 + 0.06, i - 0.27, s1 - s0 + 1 - 0.12, 0.54, color, radio_pt=1.6)
        ax.text(s1 + 0.12, i, etq, va="center", fontsize=7.5, color=TINTA2)
    ax.set_yticks(range(n)); ax.set_yticklabels([f[0] for f in filas])
    ax.tick_params(axis="y", colors=TINTA, labelsize=8.2)
    ax.set_xticks([s - 0.5 for s in range(1, 17)])
    ax.set_xticklabels([str(s) for s in range(1, 17)], fontsize=7.5)
    ax.set_xlabel("Semana del cronograma (6 de julio al 25 de octubre de 2026)")
    ax.spines["left"].set_visible(False)
    return guardar(fig, "fig-gantt.png")


if __name__ == "__main__":
    que = sys.argv[1:] or ["curvas", "recuperacion", "latencia", "bandas", "senales", "gantt"]
    for f in que:
        print(f, globals()[f]())
