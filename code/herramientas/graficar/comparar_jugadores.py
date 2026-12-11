"""Superpone los tramos reetiquetados sin modificar las capturas de entrada."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

from graficar import cargar, estilo, GESTURES, magnitudes, tramos


# Experiencia confirmada por Diego el 11/12/2026. CARLOS.txt tiene el nombre
# LUISMI por error; se conserva el documento original, sin deducir otras edades.
PLAYERS = {
    "CARLOS": {"name": "Carlos", "level": "iniciado", "color": "#2864a5", "ls": "-"},
    "CESAR": {"name": "César", "level": "avanzado", "color": "#c35f24", "ls": "--"},
    "LUISMI": {"name": "Luismi", "level": "avanzado", "color": "#167e68", "ls": ":"},
}
ORDER = ("pase", "recepcion", "tiro", "manejo", "reposo")
GRID = np.linspace(0, 100, 301)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect(folder):
    paths = sorted(folder.glob("*.csv"))  # Excluye las copias .original.bak.
    if not paths:
        raise ValueError(f"No hay CSV en {folder}")
    hashes = {p.name: sha256(p) for p in paths}
    segments, unknown = [], set()
    counts = {}
    for path in paths:
        player = path.name.split("_")[0].upper()
        if player not in PLAYERS:
            raise ValueError(f"Falta documentar el jugador de {path.name}")
        values, time, _, labels = cargar(path)
        if labels is None:
            raise ValueError(f"Faltan etiquetas: {path.name}")
        unknown.update(set(labels) - set(ORDER) - {"undefined"})
        if np.any(np.diff(time) <= 0):
            raise ValueError(f"Tiempos repetidos o desordenados: {path.name}")
        mod = magnitudes(values)
        counts[path.name] = {"player": player, "samples": len(time)}
        for label, span in tramos(labels):
            t = time[span] - time[span.start]
            segments.append({
                "file": path.name, "player": player, "label": label,
                "first": span.start + 1, "last": span.stop,
                "n": span.stop - span.start, "duration": float(t[-1]),
                "time": t, "signal": mod[span],
            })
    if unknown:
        raise ValueError(f"Etiquetas desconocidas: {sorted(unknown)}")
    return segments, hashes, counts


def matching(segments, player, label, drawable=True):
    return [s for s in segments if s["player"] == player and s["label"] == label
            and (not drawable or s["n"] >= 2)]


def overview(segments, output, captures):
    fig, axes = plt.subplots(5, 2, figsize=(14, 17.5))
    fig.subplots_adjust(left=.075, right=.985, top=.858, bottom=.10, hspace=.6, wspace=.2)
    fig.suptitle("Gestos superpuestos por jugador", y=.985, fontsize=23, weight="bold")
    fig.text(.5, .956, f"{captures} capturas reetiquetadas · misma amplitud física · duración de cada tramo: 0–100 %",
             ha="center", fontsize=12, color="#435169")
    handles = [Line2D([], [], color=p["color"], lw=2.8, ls=p["ls"],
                      label=f'{p["name"]} · {p["level"]}') for p in PLAYERS.values()]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(.5, .939), ncol=3, frameon=False, fontsize=12)
    fig.text(.5, .904, "Líneas finas: todos los tramos con ≥2 muestras  |  Línea gruesa: mediana por jugador",
             ha="center", fontsize=10.5, color="#435169")
    for row, label in enumerate(ORDER):
        total = [s for s in segments if s["label"] == label and s["n"] >= 2]
        for channel, axis in enumerate(axes[row]):
            estilo(axis)
            for player, meta in PLAYERS.items():
                spans = matching(segments, player, label)
                normalized = []
                for span in spans:
                    phase = 100 * span["time"] / span["duration"]
                    signal = span["signal"][:, channel]
                    axis.plot(phase, signal, color=meta["color"], alpha=.13, lw=.65)
                    normalized.append(np.interp(GRID, phase, signal))
                if normalized:
                    axis.plot(GRID, np.median(normalized, axis=0), color=meta["color"],
                              ls=meta["ls"], lw=2.1, zorder=5)
            signal_name = "aceleración" if channel == 0 else "giro"
            axis.set_title(f"{GESTURES[label][0]} · {signal_name}", loc="left", fontsize=13, weight="bold", pad=20)
            if channel == 0:
                count_text = "  ·  ".join(f'{m["name"]}: {len(matching(segments, p, label))}'
                                         for p, m in PLAYERS.items())
                axis.text(0, 1.025, f"Tramos dibujados — {count_text}", transform=axis.transAxes,
                          fontsize=9, color="#435169")
            else:
                axis.text(0, 1.025, "Mismas muestras y alineación que el panel de aceleración",
                          transform=axis.transAxes, fontsize=9, color="#435169")
            peak = max((float(s["signal"][:, channel].max()) for s in total), default=1)
            axis.set(xlim=(0, 100), ylim=(0, peak * 1.07), xticks=[0, 25, 50, 75, 100],
                     ylabel="|a| [g]" if channel == 0 else "|ω| [°/s]")
            axis.tick_params(labelsize=9)
    for axis in axes[-1]:
        axis.set_xlabel("Progreso del tramo etiquetado [%]")
    fig.text(.075, .018,
             "Sin normalizar amplitud ni filtrar. La aceleración incluye gravedad. El inicio es el de la etiqueta, no un impacto detectado.\n"
             "Manejo: tramos completos con varias acciones; no se alinean ciclos individuales. Se omite del dibujo una recepción de una sola muestra.\n"
             "Comparación descriptiva: 1 iniciado y 2 avanzados; no demuestra un efecto de la experiencia. Escalas verticales distintas por gesto.",
             fontsize=9, color="#435169", linespacing=1.5)
    fig.savefig(output / "gestos_por_jugador.png", dpi=180, facecolor="white")
    fig.savefig(output / "gestos_por_jugador.svg", facecolor="white")
    plt.close(fig)


def seconds_figures(segments, output):
    for label in ORDER:
        fig, axes = plt.subplots(2, 3, figsize=(14.5, 7.5), sharex=True, sharey="row")
        fig.subplots_adjust(left=.07, right=.985, top=.83, bottom=.16, hspace=.17, wspace=.12)
        fig.suptitle(f"{GESTURES[label][0]} · todos los tramos en segundos", y=.975, fontsize=20, weight="bold")
        fig.text(.5, .925, "Alineados al inicio de la etiqueta · amplitudes y duraciones originales · sin promediar",
                 ha="center", fontsize=11, color="#435169")
        for col, (player, meta) in enumerate(PLAYERS.items()):
            spans = matching(segments, player, label)
            for channel, axis in enumerate(axes[:, col]):
                estilo(axis)
                for s in spans:
                    axis.plot(s["time"], s["signal"][:, channel], color=meta["color"],
                              alpha=.28 if len(spans) > 5 else .6, lw=.8)
                axis.margins(x=.01)
            durations = [s["duration"] for s in spans]
            duration_text = f" · mediana {np.median(durations):.2f} s" if durations else ""
            axes[0, col].set_title(f'{meta["name"]} · {meta["level"]}\n{len(spans)} tramos{duration_text}',
                                   color=meta["color"], fontsize=11, pad=12)
            axes[1, col].set_xlabel("Tiempo desde el inicio de la etiqueta [s]")
        all_spans = [s for s in segments if s["label"] == label and s["n"] >= 2]
        for channel in range(2):
            peak = max((float(s["signal"][:, channel].max()) for s in all_spans), default=1)
            axes[channel, 0].set_ylim(0, peak * 1.07)
        longest = max((s["duration"] for s in all_spans), default=1)
        axes[0, 0].set_xlim(0, longest * 1.01)
        axes[0, 0].set_ylabel("|a| [g]")
        axes[1, 0].set_ylabel("|ω| [°/s]")
        fig.text(.07, .045,
                 "Escalas comunes entre los tres jugadores. La aceleración incluye gravedad. Cada curva es un tramo contiguo de la misma etiqueta.\n"
                 "Los tramos de manejo contienen varias acciones; los de reposo no son una referencia de inmovilidad validada.\n"
                 "Se omiten del dibujo los tramos de una sola muestra; se conservan en tramos.csv.",
                 fontsize=9, color="#435169", linespacing=1.5)
        fig.savefig(output / f"{label}_segundos.png", dpi=170, facecolor="white")
        plt.close(fig)


def report(segments, hashes, counts, folder, output):
    with (output / "tramos.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(["archivo", "jugador", "experiencia", "etiqueta", "primera_fila_datos",
                         "ultima_fila_datos", "muestras", "duracion_s", "pico_a_g", "pico_giro_dps", "dibujado"])
        for s in segments:
            writer.writerow([s["file"], s["player"], PLAYERS[s["player"]]["level"], s["label"],
                             s["first"], s["last"], s["n"], f'{s["duration"]:.6f}',
                             *[f"{v:.6f}" for v in s["signal"].max(axis=0)], s["n"] >= 2])
    (output / "fuentes.json").write_text(json.dumps({
        "dataset": str(folder.resolve()), "sha256": hashes, "capturas": counts,
        "experiencia": {p: m["level"] for p, m in PLAYERS.items()},
        "fuente_experiencia": "Confirmación explícita de Diego en el chat, 11/12/2026",
        "metodo": "Normas euclídeas; fase 0–100%; interpolación lineal a 301 puntos solo para la mediana; cada tramo pesa igual; sin filtros",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# Comparación del dataset reetiquetado", "",
             "[Vista superpuesta](gestos_por_jugador.png) · [SVG](gestos_por_jugador.svg)", "",
             f"Se analizaron {len(counts)} CSV y {sum(c['samples'] for c in counts.values()):,} muestras, "
             f"con {len(segments)} tramos de gesto/reposo; `undefined` no se representa. "
             f"Se dibujan {sum(s['n'] >= 2 for s in segments)} tramos y se conserva todo en [tramos.csv](tramos.csv).", "",
             "| Gesto | Carlos · iniciado | César · avanzado | Luismi · avanzado |",
             "| --- | ---: | ---: | ---: |"]
    for label in ORDER:
        cells = []
        for player in PLAYERS:
            spans = matching(segments, player, label, drawable=False)
            durations = [s["duration"] for s in spans if s["n"] >= 2]
            median = f"{np.median(durations):.3f} s" if durations else "sin curva"
            cells.append(f"{len(spans)} tramos · {median}")
        lines.append(f"| [{GESTURES[label][0]}]({label}_segundos.png) | " + " | ".join(cells) + " |")
    lines += ["", "Las duraciones de la tabla son medianas de los tramos con al menos dos muestras, desde la primera hasta la última muestra.", "",
              "## Cómo leer las figuras", "",
              "La vista conjunta conserva amplitudes físicas y superpone todos los tramos con líneas finas. "
              "El tiempo de cada tramo se transforma a 0–100 % para comparar la forma. "
              "Las líneas gruesas son medianas punto a punto tras interpolar cada tramo a 301 puntos; no son una captura real ni una estimación del efecto de la experiencia. "
              "Cada tramo pesa igual. La figura SVG permite ampliar. Las cinco vistas en segundos conservan la duración original y usan escalas comunes entre jugadores.", "",
              "## Alcance y cautelas", "",
              "- La unidad es un tramo contiguo etiquetado, no una repetición identificada mediante vídeo. Un tramo de manejo contiene múltiples acciones.",
              "- Hay una recepción de Luismi de una sola muestra: figura en el inventario pero no puede interpolarse ni dibujarse como curva.",
              "- La aceleración incluye gravedad. Se representan normas de tres ejes, no velocidad lineal; no se filtra ni se normaliza la amplitud.",
              "- Se confirma Carlos iniciado y César/Luismi avanzados según Diego el 11/12/2026. `CARLOS.txt` dice LUISMI en el nombre: se conserva el original y no se usan sus otros metadatos personales.",
              "- Luismi figura como LEFT y los otros como RIGHT. Su nota de campo también registra que soltó el sensor varias veces entre 01 y 03. No se pueden separar estos factores de la experiencia.",
              "- Solo hay un iniciado y dos avanzados, con distinta cantidad de capturas y tramos. No se agrupan como si fueran réplicas independientes de cada nivel.",
              "- Se incluyen todas las capturas reetiquetadas; las anotaciones subjetivas de calidad de César 01/02 no se usan como filtro.",
              "- Los CSV y las copias originales no se modifican. `fuentes.json` guarda sus hashes SHA-256 y `tramos.csv` identifica archivo y filas de cada curva.", "",
              "## Reproducir", "", "Desde la raíz del repositorio:", "", "```powershell",
              "python code/herramientas/graficar/comparar_jugadores.py --dataset doc/dataset --salida doc/dataset/comparacion_jugadores",
              "```", ""]
    (output / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    segments, hashes, counts = collect(args.dataset)
    args.salida.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                         "axes.labelcolor": "#25364a", "text.color": "#25364a"})
    overview(segments, args.salida, len(counts))
    seconds_figures(segments, args.salida)
    report(segments, hashes, counts, args.dataset, args.salida)
    assert hashes == {name: sha256(args.dataset / name) for name in hashes}, "Se modificó una captura"
    print(f"{len(counts)} CSV; {len(segments)} tramos; {sum(s['n'] >= 2 for s in segments)} curvas; SHA-256 de entradas sin cambios.")
    print(args.salida.resolve())


if __name__ == "__main__":
    main()
