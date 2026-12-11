"""Duraciones etiquetadas y simulación temporal; no entrena un clasificador."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "graficar"))
from graficar import cargar, magnitudes


LABELS = {"pase": "Pase", "recepcion": "Recepción", "tiro": "Tiro",
          "manejo": "Manejo", "reposo": "Reposo", "undefined": "Sin etiqueta"}
DISCRETE = ("pase", "recepcion", "tiro")
PLAYERS = {"CARLOS": ("Carlos", "iniciado", "#2864a5"),
           "CESAR": ("César", "avanzado", "#c35f24"),
           "LUISMI": ("Luismi", "avanzado", "#167e68")}
CANDIDATES = (.5, .75, 1., 1.25, 1.5, 2., 2.5, 3.)
EPS = 1e-8


def player_info(player):
    return PLAYERS.get(player, (player.title(), "sin documentar", "#695499"))


@dataclass
class Segment:
    file: str
    player: str
    label: str
    block: int
    first: int  # Índice de muestra, base 0; stop es exclusivo.
    stop: int
    start: float
    end: float
    timestamp_span: float
    peak_a: float
    peak_w: float

    @property
    def duration(self):
        return self.end - self.start

    @property
    def n(self):
        return self.stop - self.first


@dataclass
class Block:
    start: float
    end: float
    segments: list


@dataclass
class Capture:
    path: Path
    player: str
    time: np.ndarray
    values: np.ndarray
    labels: list
    dt: float
    blocks: list
    digest: str = ""

    @classmethod
    def build(cls, path, player, time, values, labels):
        time = np.asarray(time, dtype=float)
        values = np.asarray(values, dtype=float)
        if len(time) < 2 or len(time) != len(labels) or values.shape != (len(time), 6):
            raise ValueError("La captura necesita ≥2 muestras y seis ejes por muestra.")
        delta = np.diff(time)
        if not np.isfinite(time).all() or not np.isfinite(values).all() or np.any(delta <= 0):
            raise ValueError("Señales no finitas o tiempos repetidos/desordenados.")
        if set(labels) - set(LABELS):
            raise ValueError(f"Etiquetas desconocidas: {set(labels) - set(LABELS)}")
        dt = float(np.median(delta))
        cuts = np.r_[0, np.flatnonzero(delta > 5 * dt) + 1, len(time)]
        mod = magnitudes(values)
        blocks = []
        for b, (first, stop) in enumerate(zip(cuts[:-1], cuts[1:])):
            # Al acabar un bloque no extendemos una etiqueta sobre el hueco.
            end = float(time[stop - 1] + dt)
            changes = [i for i in range(first + 1, stop) if labels[i] != labels[i - 1]]
            bounds = [int(first), *changes, int(stop)]
            segments = []
            for a, z in zip(bounds[:-1], bounds[1:]):
                segments.append(Segment(Path(path).name, player, labels[a], b, a, z,
                                        float(time[a]), float(time[z]) if z < stop else end,
                                        float(time[z - 1] - time[a]),
                                        float(mod[a:z, 0].max()), float(mod[a:z, 1].max())))
            blocks.append(Block(float(time[first]), end, segments))
        return cls(Path(path), player, time, values, list(labels), dt, blocks)

    @property
    def events(self):
        return [s for b in self.blocks for s in b.segments if s.label != "undefined"]


class Dataset:
    def __init__(self, captures, folder=None):
        self.captures = list(captures)
        self.folder = Path(folder) if folder is not None else None
        self.events = [s for c in self.captures for s in c.events]
        self.players = sorted({c.player for c in self.captures})

    @classmethod
    def load(cls, folder):
        folder = Path(folder)
        paths = sorted(folder.glob("*.csv"))
        if not paths:
            raise ValueError("La carpeta no contiene capturas CSV (se buscan solo en esa carpeta).")
        captures = []
        for path in paths:
            try:
                data = path.read_bytes()
                values, time, _, labels = cargar(path)
                if labels is None:
                    raise ValueError("Falta la columna label.")
                cap = Capture.build(path.resolve(), path.stem.split("_")[0].upper(), time, values, labels)
                if path.read_bytes() != data:
                    raise ValueError("El archivo cambió durante la lectura; vuelve a cargarlo.")
                cap.digest = hashlib.sha256(data).hexdigest()
                captures.append(cap)
            except (ValueError, OSError, csv.Error) as error:
                raise ValueError(f"{path.name}: {error}") from error
        return cls(captures, folder.resolve())

    def selected(self, player=None):
        return [c for c in self.captures if player is None or c.player == player]


def statistics_rows(dataset, player=None):
    groups = defaultdict(list)
    for s in dataset.events:
        if player is None or s.player == player:
            groups[s.player, s.label].append(s)
    rows = []
    for (p, label), spans in sorted(groups.items(), key=lambda item: (item[0][0], list(LABELS).index(item[0][1]))):
        values = np.array([s.duration for s in spans])
        rows.append(dict(player=p, label=label, n=len(spans), min=float(values.min()),
                         mean=float(values.mean()), std=float(values.std(ddof=1)) if len(values) > 1 else 0.,
                         p50=float(np.percentile(values, 50)), p90=float(np.percentile(values, 90)),
                         p95=float(np.percentile(values, 95)), max=float(values.max()),
                         singletons=sum(s.n == 1 for s in spans)))
    return rows


@dataclass
class Window:
    file: str
    player: str
    block: int
    start: float
    end: float
    assigned: str
    purity: float
    fractions: dict


@dataclass
class Simulation:
    length: float
    overlap: float
    threshold: float
    windows: list
    groups: list

    @property
    def summary(self):
        counts = Counter(w.assigned for w in self.windows)
        groups = [g for g in self.groups if g["label"] in DISCRETE]
        return {"length": self.length, "windows": len(self.windows),
                "mixed_pct": 100 * counts["mixta"] / len(self.windows) if self.windows else None,
                "background_pct": 100 * counts["undefined"] / len(self.windows) if self.windows else None,
                "contained_macro": float(np.mean([g["contained_pct"] for g in groups])) if groups else None,
                "accepted_macro": float(np.mean([g["accepted_pct"] for g in groups])) if groups else None,
                **{f"windows_{label}": counts[label] for label in LABELS if label != "undefined"}}


def simulate(dataset, length, overlap, threshold, player=None):
    if not all(np.isfinite([length, overlap, threshold])) or length <= 0 or not 0 <= overlap < 1 or not .5 <= threshold <= 1:
        raise ValueError("Ventana >0; solapamiento entre 0 y <100 %; proporción mínima entre 50 y 100 %.")
    stride = length * (1 - overlap)
    windows, groups = [], defaultdict(lambda: {"n": 0, "fits": 0, "contained": 0, "accepted": 0})
    labels = list(LABELS)
    for cap in dataset.selected(player):
        for block_index, block in enumerate(cap.blocks):
            n = max(0, int(np.floor((block.end - block.start - length + EPS) / stride)) + 1)
            # Guarda para parámetros introducidos por CLI/terceros; la UI limita el solapamiento a 90 %.
            if n > 1_000_000:
                raise ValueError("Demasiadas ventanas: reduce el solapamiento o aumenta la duración.")
            starts = block.start + np.arange(n) * stride
            ends = starts + length
            amounts = np.zeros((n, len(labels)))
            for seg in block.segments:
                intersection = np.maximum(0, np.minimum(ends, seg.end) - np.maximum(starts, seg.start))
                amounts[:, labels.index(seg.label)] += intersection
            fractions = amounts / length
            assigned = []
            for i in range(n):
                winner = int(fractions[i].argmax())
                purity = float(fractions[i, winner])
                tied = np.count_nonzero(np.isclose(fractions[i], purity, atol=1e-9, rtol=0)) > 1
                label = labels[winner] if purity + EPS >= threshold and not tied else "mixta"
                assigned.append(label)
                windows.append(Window(cap.path.name, cap.player, block_index, float(starts[i]), float(ends[i]),
                                      label, purity, dict(zip(labels, map(float, fractions[i])))))
            assigned = np.array(assigned)
            for seg in block.segments:
                if seg.label == "undefined":
                    continue
                g = groups[cap.player, seg.label]
                g["n"] += 1
                g["fits"] += seg.duration <= length + EPS
                contained = (starts <= seg.start + EPS) & (ends >= seg.end - EPS)
                g["contained"] += bool(contained.any())
                g["accepted"] += bool((contained & (assigned == seg.label)).any())
    counts = Counter((w.player, w.assigned) for w in windows)
    rows = []
    for (p, label), g in sorted(groups.items(), key=lambda item: (item[0][0], labels.index(item[0][1]))):
        event = label in DISCRETE
        rows.append({"player": p, "label": label, "n": g["n"],
                     "fits_pct": 100 * g["fits"] / g["n"] if event else None,
                     "contained_pct": 100 * g["contained"] / g["n"] if event else None,
                     "accepted_pct": 100 * g["accepted"] / g["n"] if event else None,
                     "assigned_windows": counts[p, label]})
    return Simulation(length, overlap, threshold, windows, rows)


def candidates(dataset, overlap, threshold, player=None):
    return [simulate(dataset, length, overlap, threshold, player).summary for length in CANDIDATES]


def segment_row(s):
    return {"file": s.file, "player": s.player, "label": s.label,
            "first_data_row": s.first + 1, "last_data_row": s.stop, "n": s.n,
            "start_s": s.start, "end_s": s.end, "duration_s": s.duration,
            "last_minus_first_s": s.timestamp_span, "single_sample": s.n == 1,
            "peak_a_g": s.peak_a, "peak_w_dps": s.peak_w}


def write_rows(path, rows):
    rows = list(rows)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        if rows:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter=";")
            writer.writeheader()
            writer.writerows(rows)


def export_analysis(dataset, output, length, overlap, threshold, player=None):
    output = Path(output)
    for cap in dataset.captures:
        if not cap.digest or hashlib.sha256(cap.path.read_bytes()).hexdigest() != cap.digest:
            raise ValueError(f"La captura {cap.path.name} cambió; vuelve a cargar el dataset antes de exportar.")
    result = simulate(dataset, length, overlap, threshold, player)
    compare = candidates(dataset, overlap, threshold, player)
    output.mkdir(parents=True, exist_ok=True)
    # No se permite reutilizar como salida ninguno de los archivos de captura.
    outputs = ["resumen_duraciones.csv", "tramos.csv", "cobertura_actual.csv", "comparativa_ventanas.csv", "ventanas_actuales.csv", "analisis.json", "LEEME.txt"]
    if any((output / name).resolve() == cap.path.resolve() for cap in dataset.captures for name in outputs):
        raise ValueError("La salida sobrescribiría una captura.")
    write_rows(output / outputs[0], statistics_rows(dataset, player))
    write_rows(output / outputs[1], (segment_row(s) for s in dataset.events if player is None or s.player == player))
    write_rows(output / outputs[2], result.groups)
    write_rows(output / outputs[3], compare)
    write_rows(output / outputs[4], ({"file": w.file, "player": w.player, "block": w.block,
                                    "start_s": w.start, "end_s": w.end, "assigned": w.assigned,
                                    "purity": w.purity, **{f"fraction_{k}": v for k, v in w.fractions.items()}}
                                   for w in result.windows))
    manifest = {"generated_utc": datetime.now(timezone.utc).isoformat(),
                "inputs": {c.path.name: c.digest for c in dataset.captures},
                "dataset": str(dataset.folder),
                "settings": {"length_s": length, "overlap": overlap, "threshold": threshold, "player": player},
                "summary": result.summary,
                "experience": {p: player_info(p)[1] for p in dataset.players},
                "experience_source": "Confirmación de Diego en el chat, 11/12/2026; no se infieren datos personales de CARLOS.txt.",
                "method": "Soporte [primera muestra, siguiente etiqueta); final de bloque + intervalo mediano estimado. Huecos >5×mediana separan bloques. Sin cruzar CSV ni rellenar ventanas. Pureza por tiempo incluyendo undefined. Percentiles lineales; desviación muestral. Cobertura macro entre grupos jugador×gesto con datos. Un tramo de una muestra se incluye y se señala.",
                "caveat": "Cobertura del etiquetado, no precisión ni validación del clasificador. Manejo/reposo son tramos continuos. Tamaño de ventana y salto deben evaluarse después sin mezclar jugadores entre entrenamiento y test."}
    (output / "analisis.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "LEEME.txt").write_text(
        "ANÁLISIS DE VENTANAS IoH\n\n"
        "resumen_duraciones.csv: n, mínimo, media, mediana, P90, P95, máximo y desviación por jugador/gesto. Unidades: segundos.\n"
        "tramos.csv: archivo y filas (sin contar cabecera), soporte temporal y picos de señal.\n"
        "cobertura_actual.csv: cabe por duración; queda completo en alguna ventana de la rejilla; queda completo y aceptado como su clase.\n"
        "comparativa_ventanas.csv: mismos parámetros para varios tamaños. *_macro da igual peso a cada grupo jugador×gesto puntual.\n"
        "ventanas_actuales.csv: decisiones y proporciones de tiempo de cada etiqueta. Se incluye undefined.\n"
        "analisis.json: configuración, método y SHA-256 de las capturas.\n\n"
        "No elegir solo la media ni el máximo: revisar P90/P95, valores extremos, solapamiento y mezcla de etiquetas.\n"
        "No se recomienda una longitud final ni se mide precisión. Para un clasificador de ventana fija, evaluar una longitud común antes de conocer la clase.\n"
        "Manejo y reposo son actividades continuas; su tramo completo no es una única acción que deba caber en una ventana.\n"
        "Una sola muestra puede ser una etiqueta accidental: se conserva y se señala para revisión.\n"
        "Las ventanas solapadas no son ejemplos independientes; separar jugadores/capturas antes de entrenar y validar.\n",
        encoding="utf-8")
    return result, compare
