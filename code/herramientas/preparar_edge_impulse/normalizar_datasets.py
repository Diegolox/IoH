"""Versión normalizada (z-score por eje) de los datasets de Edge Impulse.

La media y la desviación de cada eje salen solo de `training` y se aplican igual
a `training` y `testing`: normalizado = (valor - media) / desviacion.
"""
import argparse
import json
from pathlib import Path

import numpy as np


def read(path):
    header, *rows = path.read_text(encoding="utf-8").splitlines()
    return header, np.array([[float(v) for v in row.split(",")] for row in rows])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--parametros", type=Path, required=True, help="JSON con media y desviación por dataset")
    args = parser.parse_args()
    if args.salida.exists() or args.parametros.exists():
        raise SystemExit("La salida ya existe; no se sobrescribe.")
    result = {}
    for folder in sorted(p for p in args.entrada.iterdir() if p.is_dir()):
        data = {c: {p.name: read(p) for p in sorted((folder / c).glob("*.csv"))} for c in ("training", "testing")}
        header = next(iter(data["training"].values()))[0]
        if any(h != header for files in data.values() for h, _ in files.values()):
            raise SystemExit(f"Cabeceras distintas en {folder}")
        train = np.concatenate([values[:, 1:] for _, values in data["training"].values()])
        # Se redondea antes de aplicar: el JSON contiene los valores exactos usados.
        mean, std = np.round(train.mean(axis=0), 6), np.round(train.std(axis=0), 6)
        if not (std > 0).all():
            raise SystemExit(f"Eje sin variación en {folder}")
        axes = header.split(",")[1:]
        result[folder.name] = dict(media=dict(zip(axes, mean.tolist())), desviacion=dict(zip(axes, std.tolist())),
                                   ventanas_training=len(data["training"]), ventanas_testing=len(data["testing"]))
        for category, files in data.items():
            target = args.salida / folder.name / category
            target.mkdir(parents=True)
            for name, (_, values) in files.items():
                scaled = (values[:, 1:] - mean) / std
                lines = [header] + [",".join([str(int(t)), *(f"{v:.6f}" for v in row)]) for t, row in zip(values[:, 0], scaled)]
                (target / name).write_bytes(("\r\n".join(lines) + "\r\n").encode())
    args.parametros.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
