"""Dataset de Edge Impulse con los tres jugadores en train y en test.

Test: los mismos gestos reservados por `preparar_por_jugador.py`, sin aumentos.
Train: el mismo número de ventanas para cada combinación de jugador y clase,
repartidas entre todos sus gestos. Si hay pocos gestos se toman más encuadres
de cada uno. Ninguna ventana de train comparte tiempo con una de test.
"""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import numpy as np

from preparar_edge_impulse import AXES, DISCRETE, EPS, HZ, LENGTH, N, Dataset
from preparar_por_jugador import split_windows

STEP = .05


def candidates(cap, test):
    """Inicios posibles de train por gesto o tramo, cada 50 ms."""
    held = {(t.block, t.event_id) for t in test if t.label in DISCRETE}
    result = defaultdict(dict)
    for bi, block in enumerate(cap.blocks):
        points = [s for s in block.segments if s.label in DISCRETE]
        for si, seg in enumerate(block.segments):
            event = f"b{bi:02d}_e{si:04d}"
            if seg.label == "undefined" or (bi, event) in held:
                continue
            if seg.label in DISCRETE:
                if seg.n < 2 or seg.duration > LENGTH - .1 + EPS:
                    continue
                low = max([block.start, seg.end - LENGTH + .05] + [o.end for o in points if o is not seg and o.end <= seg.start + EPS])
                high = min([block.end - LENGTH, seg.start - .05] + [o.start - LENGTH for o in points if o is not seg and o.start >= seg.end - EPS])
            else:
                low, high = seg.start, seg.end - LENGTH
            if low > high + EPS:
                continue
            starts = low + STEP * np.arange(int(np.floor((high - low + EPS) / STEP)) + 1)
            free = [float(s) for s in starts if not any(t.block == bi and s < t.end - EPS and t.start < s + LENGTH - EPS for t in test)]
            if free:
                result[seg.label][event] = (bi, free)
    return result


def share(capacity, total):
    """Reparte `total` por igual sin superar la capacidad de cada gesto."""
    if sum(capacity) < total:
        raise ValueError(f"Solo hay {sum(capacity)} encuadres para {total} ventanas")
    counts = [0] * len(capacity)
    while sum(counts) < total:
        open_ = [i for i, c in enumerate(counts) if c < capacity[i]]
        lowest = min(counts[i] for i in open_)
        level = [i for i in open_ if counts[i] == lowest]
        missing = total - sum(counts)
        if missing < len(level):
            level = [level[int((k + .5) * len(level) / missing)] for k in range(missing)]
        for i in level:
            counts[i] += 1
    return counts


def pick(free, count):
    """`count` inicios repartidos por todo el margen disponible."""
    return [free[int((k + .5) * len(free) / count)] for k in range(count)]


def write_window(folder, cap, take, label, event, name, bi, start):
    query = start + np.arange(N) / HZ
    block = cap.blocks[bi]
    if start < block.start - EPS or start + LENGTH > block.end + EPS or query[-1] > cap.time[-1] + EPS:
        raise ValueError(f"Ventana fuera de soporte: {cap.path.name} {event}")
    values = np.column_stack([np.interp(query, cap.time, cap.values[:, k]) for k in range(6)])
    lines = [",".join(["timestamp", *AXES])]
    lines += [",".join([str(i * 10), *(f"{v:.8f}" for v in row)]) for i, row in enumerate(values)]
    path = folder / f"{label}.exp4_{cap.player}_{take}_{event}_{name}.csv"
    if path.exists():
        raise ValueError(f"Nombre repetido: {path.name}")
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--excluir", nargs="*", default=[], help="Tomas que no entran, por ejemplo LUISMI_03")
    parser.add_argument("--por-grupo", type=int, default=48, help="Ventanas de train por jugador y clase")
    args = parser.parse_args()
    if args.salida.exists():
        raise SystemExit("La salida ya existe; no se sobrescribe.")
    captures = [c for c in Dataset.load(args.entrada).captures
                if not any(c.path.name.startswith(e + "_") for e in args.excluir)]
    groups, tests = defaultdict(list), []
    for cap in captures:
        take = cap.path.stem.split("_")[1]
        _, test, _ = split_windows(cap)
        tests += [(cap, take, t) for t in test]
        for label, events in candidates(cap, test).items():
            groups[cap.player, label] += [(cap, take, event, bi, free) for event, (bi, free) in events.items()]
    plan = {key: share([len(e[4]) for e in events], args.por_grupo) for key, events in sorted(groups.items())}
    for category in ("training", "testing"):
        (args.salida / category).mkdir(parents=True)
    for key, counts in plan.items():
        for (cap, take, event, bi, free), count in zip(groups[key], counts):
            for j, start in enumerate(pick(free, count)):
                write_window(args.salida / "training", cap, take, key[1], event, f"mezcla_{j:04d}", bi, start)
    for cap, take, t in tests:
        write_window(args.salida / "testing", cap, take, t.label, t.event_id, t.variant, t.block, t.start)
    summary = Counter((cap.player, t.label) for cap, _, t in tests)
    print(json.dumps(dict(
        training=[dict(jugador=k[0], clase=k[1], ventanas=sum(c), gestos=sum(v > 0 for v in c), max_por_gesto=max(c)) for k, c in plan.items()],
        testing=[dict(jugador=k[0], clase=k[1], ventanas=v) for k, v in sorted(summary.items())]), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
