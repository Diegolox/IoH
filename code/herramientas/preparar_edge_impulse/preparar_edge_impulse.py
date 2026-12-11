"""Exportación local trazable de capturas a ventanas para Edge Impulse."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analizar_ventanas"))
from modelo import Capture, Dataset, DISCRETE

AXES = ("ax_g", "ay_g", "az_g", "gx_dps", "gy_dps", "gz_dps")
LENGTH = 2.0
HZ = 100
N = 200
EPS = 1e-8


@dataclass
class Crop:
    start: float
    label: str
    event_id: str
    variant: str
    block: int
    before: float = 0.0
    after: float = 0.0

    @property
    def end(self):
        return self.start + LENGTH


def build_windows(cap, augment=True, stride=.25):
    """Contexto asimétrico; sin cruzar huecos, archivos u otro gesto puntual."""
    windows, issues = [], []
    for bi, block in enumerate(cap.blocks):
        discrete = [s for s in block.segments if s.label in DISCRETE]
        for si, seg in enumerate(block.segments):
            event = f"b{bi:02d}_e{si:04d}"
            if seg.label == "undefined":
                continue
            if seg.label not in DISCRETE:
                count = max(0, int(np.floor((seg.duration - LENGTH + EPS) / stride)) + 1)
                for j in range(count):
                    windows.append(Crop(seg.start + j * stride, seg.label, event,
                                        f"continua_{j:04d}", bi))
                if not count:
                    issues.append(dict(event_id=event, label=seg.label, reason="continuous_shorter_than_2s"))
                continue
            reason = "single_sample" if seg.n < 2 else "event_too_long" if seg.duration > LENGTH - .1 + EPS else None
            if reason:
                issues.append(dict(event_id=event, label=seg.label, reason=reason))
                continue
            # Conservamos al menos 50 ms de contexto a cada lado.
            low = max(block.start, seg.end - LENGTH + .05)
            high = min(block.end - LENGTH, seg.start - .05)
            for other in discrete:
                if other is seg:
                    continue
                if other.end <= seg.start + EPS:
                    low = max(low, other.end)
                elif other.start >= seg.end - EPS:
                    high = min(high, other.start - LENGTH)
            if low > high + EPS:
                issues.append(dict(event_id=event, label=seg.label, reason="insufficient_clean_context"))
                continue
            seen = set()
            variants = ((.2, "antes20"), (.5, "centrada"), (.8, "antes80")) if augment else ((.5, "centrada"),)
            for fraction, name in variants:
                start = float(np.clip(seg.start - (LENGTH - seg.duration) * fraction, low, high))
                key = round(start, 8)
                if key in seen:
                    continue
                seen.add(key)
                windows.append(Crop(start, seg.label, event, name, bi,
                                    seg.start - start, start + LENGTH - seg.end))
    return windows, issues


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export_dataset(dataset, output, test_player):
    output = Path(output)
    if output.exists():
        raise ValueError("La salida ya existe; utiliza una carpeta nueva para conservar las exportaciones previas.")
    if test_player not in dataset.players or len(dataset.players) < 2:
        raise ValueError("El jugador de prueba debe existir y quedar al menos otro jugador para entrenar.")
    # Validar todo antes de crear resultados.
    for cap in dataset.captures:
        if not re.match(r"^[A-Z]+_\d{2}_", cap.path.name):
            raise ValueError(f"Nombre sin jugador/toma explícitos: {cap.path.name}")
        if sha(cap.path) != cap.digest:
            raise ValueError(f"La fuente cambió: {cap.path}")
    output.mkdir(parents=True)
    upload = output / "para_subir"
    upload.mkdir()
    for category in ("training", "testing"):
        (upload / category).mkdir()
    manifest = dict(window_ms=2000, interval_ms=10, hz=HZ, samples_per_window=N,
                    experiment=4, test_player=test_player, training_players=[p for p in dataset.players if p != test_player],
                    training_context_fractions_before=[.2, .5, .8], test_augmented=False,
                    continuous_stride_training_ms=250, continuous_stride_testing_ms=2000,
                    method="Linear interpolation in sensor time; no padding, stretching, normalization or calibration; no explicit anti-alias filter.",
                    inputs={c.path.name: c.digest for c in dataset.captures},
                    raw_rows=0, windows=0, issues=[])
    infos, inventory, counts = [], [], Counter()
    meta = ["jugador", "experimento", "muestra", "archivo_origen", "categoria"]
    win_fields = meta + ["ventana_id", "evento_id", "variante", "label", "label_original",
                         "timestamp", "tiempo_origen_s", *AXES]
    raw_path = output / "todos_los_datos_etiquetados.csv"
    long_path = output / "ventanas_2s.csv"
    with raw_path.open("w", encoding="utf-8", newline="") as raw_f, long_path.open("w", encoding="utf-8", newline="") as long_f:
        raw_writer = None
        long_writer = csv.DictWriter(long_f, fieldnames=win_fields)
        long_writer.writeheader()
        for cap in dataset.captures:
            test = cap.player == test_player
            category = "testing" if test else "training"
            take = cap.path.stem.split("_")[1]
            metadata = dict(jugador=cap.player, experimento="4", muestra=take,
                            archivo_origen=cap.path.name, categoria=category)
            with cap.path.open(encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f, delimiter=";")
                original_fields = reader.fieldnames
                if raw_writer is None:
                    raw_writer = csv.DictWriter(raw_f, fieldnames=meta + ["fila_origen", "tiempo_sensor_s"] + original_fields)
                    raw_writer.writeheader()
                elif list(raw_writer.fieldnames[len(meta) + 2:]) != original_fields:
                    raise ValueError("Esquemas de CSV diferentes; no se omiten columnas silenciosamente.")
                for i, row in enumerate(reader):
                    raw_writer.writerow(dict(metadata, fila_origen=i + 1, tiempo_sensor_s=f"{cap.time[i]:.6f}", **row))
                    manifest["raw_rows"] += 1
            crops, issues = build_windows(cap, augment=not test, stride=LENGTH if test else .25)
            manifest["issues"].extend(dict(metadata, **issue) for issue in issues)
            for j, crop in enumerate(crops):
                window_id = f"exp4_{cap.player}_{take}_{crop.event_id}_{crop.variant}"
                query = crop.start + np.arange(N) / HZ
                block = cap.blocks[crop.block]
                if crop.start < block.start - EPS or crop.end > block.end + EPS or query[-1] > cap.time[-1] + EPS:
                    raise ValueError(f"Ventana fuera de soporte: {window_id}")
                values = np.column_stack([np.interp(query, cap.time, cap.values[:, axis]) for axis in range(6)])
                if not np.isfinite(values).all():
                    raise ValueError(f"Valores no finitos: {window_id}")
                original_labels = [cap.labels[i] for i in np.searchsorted(cap.time, query + EPS, side="right") - 1]
                relative = Path(category) / f"{crop.label}.{window_id}.csv"
                samples = [dict(timestamp=i * 10, **{a: f"{values[i, k]:.8f}" for k, a in enumerate(AXES)}) for i in range(N)]
                write_csv(upload / relative, ["timestamp", *AXES], samples)
                for i, sample in enumerate(samples):
                    long_writer.writerow(dict(metadata, ventana_id=window_id, evento_id=crop.event_id,
                                              variante=crop.variant, label=crop.label, label_original=original_labels[i],
                                              tiempo_origen_s=f"{query[i]:.9f}", **sample))
                item_metadata = dict(metadata, ventana_id=window_id, evento_id=crop.event_id,
                                     variante=crop.variant, inicio_s=f"{crop.start:.9f}",
                                     contexto_antes_s=f"{crop.before:.9f}", contexto_despues_s=f"{crop.after:.9f}")
                infos.append(dict(path=relative.as_posix(), category=category,
                                  label=dict(type="label", label=crop.label), metadata=item_metadata))
                inventory.append(dict(item_metadata, label=crop.label, fin_s=f"{crop.end:.9f}",
                                      muestras=N, sha256=sha(upload / relative)))
                counts[category, cap.player, crop.label] += 1
    (upload / "info.labels").write_text(json.dumps(dict(version=1, files=infos), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    fields = list(inventory[0]) if inventory else ["ventana_id", "label"]
    write_csv(output / "indice_ventanas.csv", fields, inventory)
    manifest["windows"] = len(infos)
    manifest["counts"] = [dict(category=k[0], player=k[1], label=k[2], windows=v) for k, v in sorted(counts.items())]
    # El ZIP contiene exclusivamente los CSV importables y su anotación.
    package = output / "edge_impulse_2s.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(upload.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(upload).as_posix())
    manifest["package_sha256"] = sha(package)
    manifest["output_sha256"] = {p.name: sha(p) for p in (raw_path, long_path, output / "indice_ventanas.csv", upload / "info.labels")}
    for cap in dataset.captures:
        if sha(cap.path) != cap.digest:
            raise ValueError(f"La fuente cambió durante la exportación: {cap.path}")
    (output / "manifiesto.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--test-player", choices=("CARLOS", "CESAR", "LUISMI"), required=True)
    args = parser.parse_args()
    result = export_dataset(Dataset.load(args.entrada), args.salida, args.test_player)
    print(json.dumps({k: result[k] for k in ("raw_rows", "windows", "counts", "issues")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
