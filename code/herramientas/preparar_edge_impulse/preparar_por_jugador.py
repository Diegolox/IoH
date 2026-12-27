"""Un dataset de Edge Impulse por jugador, con train y test del mismo jugador.

En cada toma y clase puntual, el último 25 % de los gestos va a prueba. En manejo
y reposo va a prueba el último 25 % de cada tramo. Se descartan las ventanas de
entrenamiento que comparten tiempo con alguna de prueba.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import zipfile

import numpy as np

from preparar_edge_impulse import AXES, DISCRETE, EPS, HZ, LENGTH, N, Dataset, build_windows, sha, write_csv

TEST_FRACTION = .25


def split_windows(cap):
    """Devuelve (entrenamiento, prueba, incidencias) de una toma."""
    train, issues = build_windows(cap, augment=True, stride=.25)
    single, _ = build_windows(cap, augment=False, stride=.25)
    test_events, test = set(), []
    for label in DISCRETE:
        events = sorted({(c.block, c.start + c.before, c.event_id) for c in single if c.label == label})
        count = math.floor(len(events) * TEST_FRACTION + .5)
        test_events |= {e[2] for e in events[len(events) - count:]}
    test += [c for c in single if c.label in DISCRETE and c.event_id in test_events]
    for bi, block in enumerate(cap.blocks):
        for si, seg in enumerate(block.segments):
            if seg.label in DISCRETE or seg.label == "undefined":
                continue
            # Sin solape entre ventanas de prueba, contadas desde el final del tramo.
            possible = math.floor((seg.duration + EPS) / LENGTH)
            count = max(1, math.floor(possible * TEST_FRACTION + .5)) if possible >= 2 else 0
            event = f"b{bi:02d}_e{si:04d}"
            template = next((c for c in train if c.event_id == event), None)
            for j in range(count):
                start = seg.end - (count - j) * LENGTH
                test.append(type(template)(start, seg.label, event, f"continua_{j:04d}", bi))
    kept = [c for c in train if c.event_id not in test_events
            and not any(c.block == t.block and c.start < t.end - EPS and t.start < c.end - EPS for t in test)]
    return kept, test, issues


def export_player(captures, output, excluded=()):
    output.mkdir(parents=True)
    infos, inventory, issues, contents = [], [], [], {}
    windows, events = Counter(), {}
    for cap in captures:
        take = cap.path.stem.split("_")[1]
        train, test, found = split_windows(cap)
        issues += [dict(muestra=take, **i) for i in found]
        for category, crops in (("training", train), ("testing", test)):
            for crop in crops:
                query = crop.start + np.arange(N) / HZ
                block = cap.blocks[crop.block]
                if crop.start < block.start - EPS or crop.end > block.end + EPS or query[-1] > cap.time[-1] + EPS:
                    raise ValueError(f"Ventana fuera de soporte: {cap.path.name} {crop}")
                values = np.column_stack([np.interp(query, cap.time, cap.values[:, k]) for k in range(6)])
                window_id = f"exp4_{cap.player}_{take}_{crop.event_id}_{crop.variant}"
                relative = f"{category}/{crop.label}.{window_id}.csv"
                lines = [",".join(["timestamp", *AXES])]
                lines += [",".join([str(i * 10), *(f"{v:.8f}" for v in row)]) for i, row in enumerate(values)]
                if relative in contents:
                    raise ValueError(f"Nombre repetido: {relative}")
                contents[relative] = ("\r\n".join(lines) + "\r\n").encode()
                meta = dict(jugador=cap.player, experimento="4", muestra=take, archivo_origen=cap.path.name,
                            categoria=category, ventana_id=window_id, evento_id=crop.event_id,
                            variante=crop.variant, inicio_s=f"{crop.start:.9f}")
                infos.append(dict(path=relative, name=Path(relative).name, category=category,
                                  label=dict(type="label", label=crop.label), metadata=meta))
                inventory.append(dict(meta, label=crop.label, fin_s=f"{crop.end:.9f}"))
                windows[category, crop.label] += 1
                events.setdefault((category, crop.label), set()).add((take, crop.event_id))
    contents["info.labels"] = (json.dumps(dict(version=1, files=infos), indent=2, ensure_ascii=False) + "\n").encode()
    package = output / f"edge_impulse_2s_{captures[0].player.lower()}.zip"
    with zipfile.ZipFile(package, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(contents):
            z.writestr(name, contents[name])
    write_csv(output / "indice_ventanas.csv", list(inventory[0]), inventory)
    manifest = dict(player=captures[0].player, window_ms=2000, hz=HZ, samples_per_window=N, test_fraction=TEST_FRACTION,
                    inputs={c.path.name: c.digest for c in captures}, excluded_captures=list(excluded),
                    counts=[dict(category=k[0], label=k[1], windows=v, events=len(events[k])) for k, v in sorted(windows.items())],
                    issues=issues, package_sha256=sha(package))
    (output / "manifiesto.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--excluir", nargs="*", default=[], help="Tomas que no entran, por ejemplo LUISMI_03")
    args = parser.parse_args()
    dataset = Dataset.load(args.entrada)
    targets = {p: args.salida / f"edge_impulse_2s_{p.lower()}" for p in dataset.players}
    if any(t.exists() for t in targets.values()):
        raise SystemExit("Alguna carpeta de salida ya existe; no se sobrescribe.")
    for player, target in targets.items():
        excluded = [e for e in args.excluir if e.startswith(player + "_")]
        captures = [c for c in dataset.captures if c.player == player
                    and not any(c.path.name.startswith(e + "_") for e in excluded)]
        print(json.dumps(export_player(captures, target, excluded), ensure_ascii=False))


if __name__ == "__main__":
    main()
