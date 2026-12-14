"""Extrae un resumen versionable del store de MLflow (corrección F2).

`research/mlruns/` está en `.gitignore` —son binarios y pesan—, así que la trazabilidad
MLflow → API → consola que la tesis presenta como fortaleza existe solo en la máquina donde se
corrió. Este script recorre el store de archivos y emite dos artefactos que **sí** se versionan:

    research/docs/experiments/mlruns_summary.csv   una fila por run, métricas y params en columnas
    research/docs/experiments/mlruns_summary.md    una tabla por experimento, citable

No toca el store: solo lee.

Uso (desde la raíz del repo):
    python -m research.ml.export_mlruns_summary
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import pathlib

import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
MLRUNS = REPO_ROOT / "research" / "mlruns"
OUT_DIR = REPO_ROOT / "research" / "docs" / "experiments"

# RunStatus de MLflow: el store guarda el entero, no el nombre.
STATUS = {1: "RUNNING", 2: "SCHEDULED", 3: "FINISHED", 4: "FAILED", 5: "KILLED"}
BASE_COLUMNS = ["experiment_name", "experiment_id", "run_id", "run_name", "start_time", "status"]


def _read_yaml(path: pathlib.Path) -> dict:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def _last_metric(path: pathlib.Path) -> float | None:
    """Último valor registrado de una métrica (`timestamp valor step` por línea)."""
    best: tuple[int, float] | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        step = int(parts[2]) if len(parts) > 2 else 0
        value = float(parts[1])
        if best is None or step >= best[0]:
            best = (step, value)
    return best[1] if best else None


def _read_dir(directory: pathlib.Path, reader) -> dict:
    if not directory.is_dir():
        return {}
    return {p.name: reader(p) for p in sorted(directory.iterdir()) if p.is_file()}


def _iso(ms: object) -> str:
    if not isinstance(ms, int):
        return ""
    return dt.datetime.fromtimestamp(ms / 1000, tz=dt.UTC).isoformat(timespec="seconds")


def collect(mlruns: pathlib.Path = MLRUNS) -> list[dict]:
    """Una fila por run, con métricas (`metric.*`) y parámetros (`param.*`) como columnas."""
    rows: list[dict] = []
    if not mlruns.is_dir():
        return rows

    for exp_dir in sorted(mlruns.iterdir()):
        exp_meta = _read_yaml(exp_dir / "meta.yaml")
        if not exp_meta:
            continue  # .trash y directorios sueltos
        exp_name = str(exp_meta.get("name", exp_dir.name))

        for run_dir in sorted(exp_dir.iterdir()):
            run_meta = _read_yaml(run_dir / "meta.yaml")
            if not run_meta or "run_id" not in run_meta:
                continue
            tags = _read_dir(run_dir / "tags", lambda p: p.read_text(encoding="utf-8").strip())
            row = {
                "experiment_name": exp_name,
                "experiment_id": str(exp_meta.get("experiment_id", exp_dir.name)),
                "run_id": str(run_meta["run_id"]),
                "run_name": str(run_meta.get("run_name") or tags.get("mlflow.runName", "")),
                "start_time": _iso(run_meta.get("start_time")),
                "status": STATUS.get(run_meta.get("status"), str(run_meta.get("status", ""))),
            }
            for name, value in _read_dir(run_dir / "metrics", _last_metric).items():
                row[f"metric.{name}"] = value
            for name, value in _read_dir(
                run_dir / "params", lambda p: p.read_text(encoding="utf-8").strip()
            ).items():
                row[f"param.{name}"] = value
            rows.append(row)

    rows.sort(key=lambda r: (r["experiment_name"], r["start_time"]))
    return rows


def columns_of(rows: list[dict]) -> list[str]:
    """Columnas base + métricas + parámetros, en orden estable."""
    metrics = sorted({k for r in rows for k in r if k.startswith("metric.")})
    params = sorted({k for r in rows for k in r if k.startswith("param.")})
    return BASE_COLUMNS + metrics + params


def write_csv(rows: list[dict], path: pathlib.Path) -> list[str]:
    columns = columns_of(rows)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return columns


def render_markdown(rows: list[dict], *, date: str) -> str:
    lines = [
        "# Resumen del store de MLflow (trazabilidad de los experimentos)",
        "",
        f"**Generado el:** {date} · **Generado por:** `research/ml/export_mlruns_summary.py`",
        "**Corrección:** F2 de `research/docs/bitacora-correcciones-2026-08-17.md`",
        "",
        "`research/mlruns/` no se versiona (binarios pesados y regenerables), así que este "
        "extracto es la evidencia citable de que cada cifra de la tesis tiene un run detrás. El "
        "detalle completo —todas las métricas y todos los parámetros— está en "
        "[`mlruns_summary.csv`](mlruns_summary.csv).",
        "",
        f"**Total: {len(rows)} runs** en {len({r['experiment_name'] for r in rows})} experimentos.",
        "",
        "---",
        "",
    ]

    for exp in sorted({r["experiment_name"] for r in rows}):
        exp_rows = [r for r in rows if r["experiment_name"] == exp]
        metrics = sorted({k for r in exp_rows for k in r if k.startswith("metric.")})
        # Un experimento con decenas de métricas por paso no cabe en una tabla legible.
        shown = metrics[:6]
        header = ["Run", "Inicio (UTC)", "Estado", *[m.removeprefix("metric.") for m in shown]]
        lines += [
            f"## {exp} — {len(exp_rows)} runs",
            "",
            "| " + " | ".join(header) + " |",
            "|" + "---|" * len(header),
        ]
        for r in exp_rows:
            cells = [
                r["run_name"] or "—",
                r["start_time"],
                r["status"],
                *[
                    (
                        f"{r[m]:.4f}".replace(".", ",")
                        if isinstance(r.get(m), float)
                        else "—"
                    )
                    for m in shown
                ],
            ]
            lines.append("| " + " | ".join(cells) + " |")
        if len(metrics) > len(shown):
            omitted = ", ".join(m.removeprefix("metric.") for m in metrics[len(shown) :])
            lines += ["", f"Otras métricas de este experimento, solo en el CSV: {omitted}."]
        lines.append("")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Resumen versionable del store de MLflow (F2).")
    parser.add_argument("--mlruns", default=str(MLRUNS))
    parser.add_argument("--out-dir", default=str(OUT_DIR))
    parser.add_argument("--date", default=None)
    args = parser.parse_args()

    rows = collect(pathlib.Path(args.mlruns))
    if not rows:
        raise SystemExit(f"No se encontró ningún run en {args.mlruns}")

    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "mlruns_summary.csv"
    md_path = out_dir / "mlruns_summary.md"

    columns = write_csv(rows, csv_path)
    date = args.date or dt.date.today().isoformat()
    md_path.write_text(render_markdown(rows, date=date), encoding="utf-8")

    print(f"[mlruns] {len(rows)} runs · {len(columns)} columnas")
    for exp in sorted({r["experiment_name"] for r in rows}):
        print(f"  {exp}: {sum(1 for r in rows if r['experiment_name'] == exp)}")
    print(f"[out] -> {csv_path}")
    print(f"[out] -> {md_path}")


if __name__ == "__main__":
    main()
