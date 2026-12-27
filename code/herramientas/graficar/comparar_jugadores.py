"""Genera una figura por movimiento y otra de duraciones, agrupando por jugador."""
import argparse
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analizar_ventanas"))
from modelo import Dataset
from perfiles import export_profiles


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path(__file__).resolve().parents[3] / "doc" / "pre-dataset")
    parser.add_argument("--salida", type=Path)
    args = parser.parse_args()
    dataset = Dataset.load(args.dataset)
    output = args.salida or args.dataset / "comparacion_jugadores"
    export_profiles(dataset, output)
    print(f"{len(dataset.captures)} CSV agrupados por jugador; {len(dataset.events)} tramos.")
    print("5 figuras de movimiento alineado/espectro y 5 de duraciones; originales intactos.")
    print(output.resolve())


if __name__ == "__main__":
    main()
