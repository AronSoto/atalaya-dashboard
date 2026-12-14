"""Hace portable el store de MLflow reescribiendo sus rutas absolutas a rutas RELATIVAS.

El file store guarda rutas **absolutas** dentro de cada `meta.yaml`, así que basta clonar el
repositorio en otra máquina para que los runs históricos dejen de resolverse.

El enfoque anterior reapuntaba a la ruta de la máquina actual, lo que sobre Windows lo convertía
en un **no-op silencioso** (la ruta destino coincidía con la de origen) y obligaba a correrlo en
cada equipo. Ahora se escriben rutas relativas, que valen en cualquier máquina.

**Forma elegida y por qué.** MLflow resuelve las rutas relativas contra el directorio de trabajo
del proceso, no contra la raíz del store. Se comprobó sobre un store de prueba:

    artifact_location: ./<experiment_id>          -> lista los experimentos, pero
                                                     list_artifacts() devuelve VACÍO
    artifact_location: ./mlruns/<experiment_id>   -> lista los experimentos Y resuelve artefactos

Se usa la segunda, que es la que funciona con el comando documentado (`mlflow ui
--backend-store-uri ./mlruns` **desde `research/`**). La primera dejaría los artefactos
inaccesibles sin dar ningún error, que es justo el fallo silencioso que se venía arrastrando.

Uso:
    python -m research.ml.mlruns_portable            # reescribe lo que haga falta
    python -m research.ml.mlruns_portable --check    # no toca nada; sale 1 si queda algo absoluto
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
MLRUNS = REPO / "research" / "mlruns"

# artifact_location: file:///<lo que sea>/mlruns/<resto>   ->   ./mlruns/<resto>
ABSOLUTE = re.compile(
    r"^(?P<key>artifact_location|artifact_uri): (?P<uri>file:///.*?/mlruns)(?P<rest>.*)$",
    re.MULTILINE,
)


def make_relative(text: str, store_name: str) -> str:
    """Reescribe las rutas absolutas del texto de un `meta.yaml` a relativas."""
    return ABSOLUTE.sub(
        lambda m: f"{m['key']}: ./{store_name}/{m['rest'].lstrip('/')}",
        text,
    )


def retarget(mlruns: pathlib.Path = MLRUNS, *, check: bool = False) -> tuple[int, int]:
    """Devuelve (archivos revisados, archivos con rutas absolutas)."""
    store_name = mlruns.name
    seen = pending = 0

    for meta in sorted(mlruns.rglob("meta.yaml")):
        seen += 1
        text = meta.read_text(encoding="utf-8")
        new = make_relative(text, store_name)
        if new == text:
            continue
        pending += 1
        if not check:
            meta.write_text(new, encoding="utf-8")
    return seen, pending


def main() -> None:
    parser = argparse.ArgumentParser(description="Hace portables los runs de MLflow.")
    parser.add_argument("--check", action="store_true", help="no escribe; sale 1 si queda algo")
    parser.add_argument("--mlruns", default=str(MLRUNS))
    args = parser.parse_args()

    mlruns = pathlib.Path(args.mlruns)
    if not mlruns.exists():
        print(f"[mlruns] no existe {mlruns}: nada que hacer")
        return

    seen, pending = retarget(mlruns, check=args.check)
    if args.check:
        print(f"[mlruns] {seen} meta.yaml revisados · {pending} con rutas absolutas")
        if pending:
            print("[mlruns] corre `python -m research.ml.mlruns_portable` para reescribirlos")
            sys.exit(1)
        print(f"[mlruns] todo relativo. Levanta la UI desde {mlruns.parent.name}/ con:")
        print(f"[mlruns]   mlflow ui --backend-store-uri ./{mlruns.name}")
        return

    print(f"[mlruns] {seen} meta.yaml revisados · {pending} reescritos a ./{mlruns.name}/…")


if __name__ == "__main__":
    main()
