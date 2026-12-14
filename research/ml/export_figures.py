"""Exporta las figuras del Capítulo IV desde los datos ya medidos (corrección G9).

Ninguna figura se dibuja a mano ni se transcribe: cada una sale del artefacto que la sostiene
—`drift_timeline.json`, `model_metrics.json` y los CSV de Locust—, así que si una medición se
repite, la figura se regenera con un comando y no queda desincronizada.

Uso (desde la raíz del repo):
    python -m research.ml.export_figures
    python -m research.ml.export_figures --only drift
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import locale
import pathlib

import matplotlib


def _locale_es() -> str:
    """Primer locale español disponible; el nombre cambia entre Windows y Linux."""
    for nombre in ("es_ES.UTF-8", "es_ES.utf8", "Spanish_Spain.1252", "es_ES", "Spanish"):
        try:
            locale.setlocale(locale.LC_NUMERIC, nombre)
            return nombre
        except locale.Error:
            continue
    return ""  # sin locale español matplotlib se queda con el punto decimal


matplotlib.use("Agg")  # sin display: esto corre en CI y en headless
import matplotlib.pyplot as plt  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
DATA = REPO / "backend" / "app" / "data"
EXP = REPO / "research" / "docs" / "experiments"
FIGURES = REPO / "research" / "docs" / "figures"

# Paleta sobria, legible en impresión a escala de grises.
AZUL, NARANJA, GRIS, ROJO = "#1f4e79", "#c55a11", "#7f7f7f", "#c00000"
plt.rcParams.update({"font.size": 10, "figure.dpi": 150, "savefig.bbox": "tight"})

# Convenio numérico del documento: coma decimal y punto de millar. Sin esto los
# ejes salían «0.9» mientras la leyenda de la misma figura decía «0,851».
_locale_es()
plt.rcParams.update({"axes.formatter.use_locale": True})


def _json(path: pathlib.Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def fig_drift(out: pathlib.Path) -> str:
    """Estático vs adaptativo a lo largo del stream, con el drift y los reentrenamientos."""
    d = _json(DATA / "drift_timeline.json")
    tl = d["timeline"]
    x = [r["event"] for r in tl]

    fig, ax = plt.subplots(figsize=(8, 4.2))
    # El estático va ENCIMA y discontinuo: antes del drift las dos curvas son idénticas
    # (mismo modelo inicial) y si se dibuja debajo desaparece media figura.
    ax.plot(x, [r["adaptive_auprc"] for r in tl], color=AZUL, marker="o", ms=3.5,
            lw=2.2, label="Sistema adaptativo", zorder=2)
    ax.plot(x, [r["static_auprc"] for r in tl], color=GRIS, marker="s", ms=3,
            lw=1.5, ls=(0, (5, 3)), label="Modelo estático", zorder=3)

    ax.axvline(d["drift_point"], color=ROJO, ls="--", lw=1.4)
    ax.annotate("drift inducido", xy=(d["drift_point"], ax.get_ylim()[1]),
                xytext=(4, -12), textcoords="offset points", color=ROJO, fontsize=9)
    for i, ev in enumerate(d["retrains"]):
        ax.axvline(ev, color=NARANJA, ls=":", lw=1.2,
                   label="reentrenamiento" if i == 0 else None)
    ax.axhline(d["recovery_target_auprc"], color=NARANJA, lw=1.0, alpha=0.7,
               label=f"objetivo 95 % = {d['recovery_target_auprc']:.3f}".replace(".", ","))

    ax.set_xlabel("Evento del stream")
    ax.set_ylabel("AUPRC por ventana")
    ax.set_title("Degradación y recuperación ante concept drift")
    ax.legend(loc="lower left", fontsize=8, framealpha=0.95)
    ax.grid(alpha=0.25, lw=0.5)
    fig.savefig(out)
    plt.close(fig)
    tr = d["tr_events"]
    return f"TR = {tr} eventos · umbral {d['recovery_threshold']:.2f}" if tr else "sin recuperación"


def fig_curvas(out_pr: pathlib.Path, out_roc: pathlib.Path) -> str:
    """Curvas PR y ROC de los tres modelos del grupo de control."""
    d = _json(DATA / "model_metrics.json")
    colores = {"XGBoost": AZUL, "LSTM": NARANJA, "Autoencoder": GRIS}

    for clave, titulo, xlab, ylab, path, diag in (
        ("pr_curve", "Curvas Precisión-Recall", "Recall", "Precisión", out_pr, False),
        ("roc_curve", "Curvas ROC", "Tasa de falsos positivos", "Tasa de verdaderos positivos",
         out_roc, True),
    ):
        fig, ax = plt.subplots(figsize=(5.2, 4.6))
        for m in d["models"]:
            curva = m[clave]
            metrica = m["auprc"] if clave == "pr_curve" else m["auc_roc"]
            sigla = "AUPRC" if clave == "pr_curve" else "AUC"
            ax.plot([p["x"] for p in curva], [p["y"] for p in curva],
                    color=colores.get(m["model"], GRIS), lw=1.8,
                    label=f"{m['model']} ({sigla} {metrica:.4f})".replace(".", ","))
        if diag:
            ax.plot([0, 1], [0, 1], color=ROJO, ls="--", lw=0.9, label="azar")
        ax.set_xlabel(xlab)
        ax.set_ylabel(ylab)
        ax.set_title(titulo)
        ax.legend(loc="upper right" if not diag else "lower right", fontsize=8)
        ax.grid(alpha=0.25, lw=0.5)
        fig.savefig(path)
        plt.close(fig)
    return " · ".join(f"{m['model']} AUPRC {m['auprc']:.4f}" for m in d["models"])


def fig_carga(out: pathlib.Path, stamp: str = "20260817") -> str:
    """Latencia y throughput frente a la concurrencia, desde los CSV de Locust."""
    niveles, p50s, p95s, rps = [], [], [], []
    for u in (1, 10, 25, 40):
        path = EXP / f"load_{stamp}_score_u{u}_stats.csv"
        if not path.exists():
            continue
        with path.open(encoding="utf-8", newline="") as fh:
            agg = next(r for r in csv.DictReader(fh) if r["Name"] == "Aggregated")
        niveles.append(u)
        p50s.append(float(agg["50%"]))
        p95s.append(float(agg["95%"]))
        rps.append(float(agg["Requests/s"]))
    if not niveles:
        return "sin CSV de carga"

    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    ax.plot(niveles, p95s, color=AZUL, marker="o", lw=1.8, label="P95")
    ax.plot(niveles, p50s, color=GRIS, marker="s", lw=1.4, ls="--", label="P50")
    ax.axhline(100, color=ROJO, ls="--", lw=1.2, label="criterio HE3 (100 ms)")
    ax.set_xlabel("Usuarios concurrentes")
    ax.set_ylabel("Latencia (ms)")
    ax.set_xticks(niveles)
    ax.set_ylim(0, max(110, max(p95s) * 1.3))
    ax.grid(alpha=0.25, lw=0.5)

    eje = ax.twinx()
    eje.plot(niveles, rps, color=NARANJA, marker="^", lw=1.4, alpha=0.85, label="throughput")
    eje.set_ylabel("Throughput (req/s)")

    lineas = ax.get_lines()[:3] + eje.get_lines()
    ax.legend(lineas, [ln.get_label() for ln in lineas], loc="upper left", fontsize=8)
    ax.set_title("Latencia y throughput de la ruta de puntuación frente a la concurrencia")
    fig.savefig(out)
    plt.close(fig)
    return " · ".join(f"{u} usr: P95 {p:.0f} ms" for u, p in zip(niveles, p95s, strict=True))


SENAL = {
    "country_freq": "País de la IP",
    "asn_freq": "Red de la IP (ASN)",
    "login_hour": "Hora del acceso",
    "login_successful": "Resultado del acceso",
    "rtt_ms": "Latencia de red (RTT)",
    "country_mismatch": "País distinto al habitual",
    "is_new_device": "Dispositivo nuevo",
    "is_night": "Franja nocturna",
}
BANDA = {"allow": "Permitir", "step_up": "Verificar MFA", "block": "Bloquear"}


def fig_indice(out_bandas: pathlib.Path, out_senales: pathlib.Path) -> str:
    """Qué contiene cada banda con los umbrales vigentes y anteriores, y qué mueve el índice."""
    d = _json(DATA / "risk_index.json")
    vig, ant = d["bands"], d["legacy"]["bands"]
    th, th_ant = d["thresholds"], d["legacy"]["thresholds"]
    bandas = list(BANDA)
    y = range(len(bandas))

    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6), sharey=True)
    for ax, clave, titulo in (
        (axes[0], "share", "Accesos que caen en la banda (%)"),
        (axes[1], "precision", "Accesos atacantes dentro de la banda (%)"),
    ):
        ax.barh([i + 0.2 for i in y], [ant[b][clave] * 100 for b in bandas], 0.4, color=GRIS,
                label=f"Anterior {th_ant['step_up']:n} / {th_ant['block']:n}")
        ax.barh([i - 0.2 for i in y], [vig[b][clave] * 100 for b in bandas], 0.4, color=AZUL,
                label=f"Vigente {th['step_up']:n} / {th['block']:n}")
        ax.set_title(titulo, fontsize=10)
        ax.grid(axis="x", alpha=0.3)
    axes[0].set_yticks(list(y), [BANDA[b] for b in bandas])
    axes[0].invert_yaxis()
    axes[1].legend(loc="lower right", fontsize=8)
    fig.suptitle("Índice de riesgo: bandas medidas en la mitad de evaluación del test", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(out_bandas)
    plt.close(fig)

    imp = d["importance"]
    cal = d["calibration"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.6, 3.6))
    ax1.barh([SENAL.get(r["feature"], r["feature"]) for r in imp],
             [r["mean_abs_shap"] for r in imp], color=AZUL)
    ax1.invert_yaxis()
    ax1.set_title("Peso global de cada señal (|SHAP| medio)", fontsize=10)
    ax1.grid(axis="x", alpha=0.3)
    ax2.plot([c["mean_score"] for c in cal], [c["attack_rate"] for c in cal], "o-", color=NARANJA,
             label="Deciles del test")
    ax2.plot([0, 1], [0, 1], "--", color=GRIS, lw=1, label="Calibración perfecta")
    ax2.set_xlabel("Puntaje medio del decil")
    ax2.set_ylabel("Tasa real de ataque")
    ax2.set_title("El índice ordena, pero no es una probabilidad", fontsize=10)
    ax2.legend(loc="upper left", fontsize=8)
    ax2.grid(alpha=0.3)
    fig.savefig(out_senales)
    plt.close(fig)

    return (
        f"Bloquear {vig['block']['share']:.1%} de accesos "
        f"(precisión {vig['block']['precision']:.1%})"
        f" frente a {ant['block']['share']:.1%} ({ant['block']['precision']:.1%}); "
        f"señal principal: {SENAL.get(imp[0]['feature'], imp[0]['feature'])}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Exporta las figuras del Capítulo IV (G9).")
    parser.add_argument("--only", choices=("drift", "curvas", "carga", "indice"), default=None)
    parser.add_argument("--out-dir", default=str(FIGURES))
    parser.add_argument("--stamp", default="20260817", help="sello de los CSV de carga")
    args = parser.parse_args()

    out = pathlib.Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    hechas: list[tuple[str, str]] = []

    if args.only in (None, "drift"):
        hechas.append(("fig-d4-drift-estatico-vs-adaptativo.png",
                       fig_drift(out / "fig-d4-drift-estatico-vs-adaptativo.png")))
    if args.only in (None, "curvas"):
        resumen = fig_curvas(out / "fig-d3-curvas-pr.png", out / "fig-d3-curvas-roc.png")
        hechas.append(("fig-d3-curvas-pr.png · fig-d3-curvas-roc.png", resumen))
    if args.only in (None, "carga"):
        hechas.append(("fig-d5-latencia-vs-concurrencia.png",
                       fig_carga(out / "fig-d5-latencia-vs-concurrencia.png", args.stamp)))
    if args.only in (None, "indice"):
        hechas.append(("fig-d6-indice-bandas.png · fig-d6-indice-senales.png",
                       fig_indice(out / "fig-d6-indice-bandas.png",
                                  out / "fig-d6-indice-senales.png")))

    print(f"[figuras] {len(hechas)} grupo(s) en {out}")
    for nombre, resumen in hechas:
        print(f"  {nombre}\n    {resumen}")
    print(f"[fecha] {dt.date.today().isoformat()}")


if __name__ == "__main__":
    main()
