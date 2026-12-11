"""Perfiles legibles por movimiento: agrupación por jugador, picos y espectros."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.signal import periodogram
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

from modelo import LABELS, DISCRETE, player_info, statistics_rows, segment_row, write_rows


FS = 100.0
LOCAL_SECONDS = .30
CONTINUOUS_SECONDS = 2.0
ORDER = (*DISCRETE, "manejo", "reposo")


def aligned_summary(profiles, grid):
    """P25/mediana/P75 solo donde hay soporte de ≥50 % de los tramos."""
    if not profiles:
        return None
    scalar = np.asarray(profiles[0][1]).ndim == 1
    arrays = []
    for time, signal in profiles:
        signal = np.asarray(signal)
        if scalar:
            signal = signal[:, None]
        arrays.append(np.column_stack([np.interp(grid, time, signal[:, i], left=np.nan, right=np.nan)
                                       for i in range(signal.shape[1])]))
    array = np.stack(arrays)
    count = np.isfinite(array[:, :, 0]).sum(axis=0)
    valid = count >= int(np.ceil(len(profiles) / 2))
    bands = np.full((3, len(grid), array.shape[2]), np.nan)
    bands[:, valid] = np.nanpercentile(array[:, valid], [25, 50, 75], axis=0)
    if scalar:
        bands = bands[:, :, 0]
    return bands[0], bands[1], bands[2], count


def vector_spectrum(values, fs=FS):
    """Suma PSD de los ejes, evitando transformar primero a la norma no lineal."""
    values = np.asarray(values, dtype=float)
    if values.ndim != 2 or values.shape[1] != 6 or len(values) < 3 or not np.isfinite(values).all():
        raise ValueError("El espectro requiere ≥3 muestras finitas de seis ejes.")
    freq, psd = periodogram(values, fs=fs, window="hann", detrend="constant", scaling="density", axis=0)
    return freq, np.column_stack((psd[:, :3].sum(axis=1), psd[:, 3:].sum(axis=1)))


def peak_time(cap, segment):
    values = cap.values[segment.first:segment.stop, 3:]
    index = int(np.linalg.norm(values, axis=1).argmax())
    return float(cap.time[segment.first + index])


def interpolate(cap, segment, start, duration):
    time = start + np.arange(round(duration * FS) + 1) / FS
    source_t = cap.time[segment.first:segment.stop]
    source_v = cap.values[segment.first:segment.stop]
    if time[0] < source_t[0] - 1e-8 or time[-1] > source_t[-1] + 1e-8:
        raise ValueError("El recorte sale del tramo etiquetado.")
    return time, np.column_stack([np.interp(time, source_t, source_v[:, i]) for i in range(6)])


def spectral_excerpt(cap, segment, duration=LOCAL_SECONDS):
    if segment.timestamp_span < duration - 1e-8:
        return None
    first, last = cap.time[segment.first], cap.time[segment.stop - 1]
    start = min(max(peak_time(cap, segment) - duration / 2, first), last - duration)
    return interpolate(cap, segment, start, duration)


def movement_data(dataset, label, player=None):
    if label not in ORDER:
        raise ValueError("Movimiento no reconocido.")
    discrete = label in DISCRETE
    time_profiles = {}
    result = {"label": label, "discrete": discrete, "players": {}, "excerpts": []}
    left, right = 0., 0.
    players = [player] if player is not None else dataset.players
    for p in players:
        spans = [s for s in dataset.events if s.player == p and s.label == label]
        p_data = {"n_events": len(spans), "durations": [s.duration for s in spans],
                  "files": len({s.file for s in spans}), "n_temporal": 0, "n_psd": 0,
                  "time_bands": None, "psd_bands": None, "singletons": sum(s.n == 1 for s in spans)}
        result["players"][p] = p_data
        profiles, spectra, continuous = [], [], []
        for s in spans:
            cap = next(c for c in dataset.captures if c.path.name == s.file)
            if discrete:
                if s.n >= 2:
                    relative_t = cap.time[s.first:s.stop] - peak_time(cap, s)
                    values = cap.values[s.first:s.stop]
                    norms = np.column_stack((np.linalg.norm(values[:, :3], axis=1), np.linalg.norm(values[:, 3:], axis=1)))
                    profiles.append((relative_t, norms))
                    left, right = min(left, relative_t[0]), max(right, relative_t[-1])
                excerpt = spectral_excerpt(cap, s)
                excerpts = [] if excerpt is None else [excerpt]
            else:
                count = int(np.floor((s.timestamp_span + 1e-8) / CONTINUOUS_SECONDS))
                excerpts = [interpolate(cap, s, s.start + i * CONTINUOUS_SECONDS, CONTINUOUS_SECONDS) for i in range(count)]
            for time, values in excerpts:
                freq, psd = vector_spectrum(values)
                spectra.append(psd)
                result["frequency"] = freq
                if not discrete:
                    rms = float(np.sqrt(np.mean(np.sum(values[:, 3:]**2, axis=1))))
                    continuous.append((rms, values))
                result["excerpts"].append({"player": p, "label": label, "file": s.file,
                    "first_data_row": s.first+1, "last_data_row": s.stop,
                    "start_s": float(time[0]), "end_s": float(time[-1]), "n": len(time),
                    "resolution_hz": FS/len(time)})
        p_data["n_psd"] = len(spectra)
        if spectra:
            p_data["psd_bands"] = np.percentile(np.stack(spectra), [25, 50, 75], axis=0)
        time_profiles[p] = profiles
        if not discrete and continuous:
            rms = np.array([c[0] for c in continuous])
            chosen = int(np.abs(rms - np.median(rms)).argmin())
            values = continuous[chosen][1]
            norms = np.column_stack((np.linalg.norm(values[:, :3], axis=1), np.linalg.norm(values[:, 3:], axis=1)))
            p_data["time_bands"] = (norms, norms, norms, np.ones(len(norms), dtype=int))
            p_data["n_temporal"] = 1
    if discrete:
        result["time"] = np.arange(np.floor(left * FS), np.ceil(right * FS)+1) / FS
        if len(result["time"]) < 2:
            result["time"] = np.arange(-100, 101) / FS
        for p in players:
            result["players"][p]["time_bands"] = aligned_summary(time_profiles[p], result["time"])
            result["players"][p]["n_temporal"] = len(time_profiles[p])
    else:
        result["time"] = np.arange(round(CONTINUOUS_SECONDS * FS)+1) / FS
    return result


def style(axis):
    axis.spines[["right", "top"]].set_visible(False)
    axis.spines[["left", "bottom"]].set_color("#aeb9c4")
    axis.grid(axis="y", color="#e0e6eb", lw=.7)
    axis.set_axisbelow(True)
    axis.tick_params(labelsize=9)


def draw_movement(fig, data, compact=False):
    fig.clear()
    axes = fig.subplots(2, 2)
    fig.subplots_adjust(left=.085, right=.985, bottom=.12 if compact else .13,
                        top=.87 if compact else .76, hspace=.75 if compact else .55, wspace=.23)
    label = LABELS[data["label"]]
    if not compact:
        fig.suptitle(f"{label} · movimiento y espectro por jugador", y=.985, fontsize=17, weight="bold")
    mode = "Alineados al máximo de giro (t = 0) · segundos reales · sin estirar la duración" if data["discrete"] else "Actividad continua · ejemplo de 2 s por jugador, con RMS de giro más cercano a la mediana"
    if not compact:
        fig.text(.5, .935, mode, ha="center", fontsize=10, color="#435169")
    handles = []
    all_times = []
    for p, values in data["players"].items():
        if not values["n_events"]:
            continue
        name, level, color = player_info(p)
        count_text = (f'{values["n_temporal"]}/{values["n_events"]} tramos válidos'
                      if data["discrete"] and values["n_temporal"] != values["n_events"]
                      else f'{values["n_events"]} tramos')
        legend_label = f"{name} · {count_text}" if compact else f'{name} · {level}\n{values["files"]} CSV agrupados · {count_text}'
        handles.append(Line2D([], [], color=color, lw=2.5, label=legend_label))
        bands = values["time_bands"]
        for channel, axis in enumerate(axes[0]):
            if bands is not None:
                lo, med, hi, count = bands
                axis.plot(data["time"], med[:, channel], color=color, lw=2)
                if data["discrete"]:
                    axis.fill_between(data["time"], lo[:, channel], hi[:, channel], color=color, alpha=.10, linewidth=0)
                valid = np.isfinite(med[:, channel])
                if valid.any():
                    all_times.extend([float(data["time"][valid][0]), float(data["time"][valid][-1])])
            if data["discrete"]:
                axis.axvline(0, color="#637385", ls="--", lw=.8, zorder=0)
        psd = values["psd_bands"]
        if psd is not None:
            for channel, axis in enumerate(axes[1]):
                freq = data["frequency"]
                mask = (freq > 0) & (freq <= 40)
                lo, med, hi = psd
                axis.plot(freq[mask], np.maximum(med[mask, channel], 1e-12), color=color,
                          lw=2, marker="o" if data["discrete"] else None, markersize=3)
                axis.fill_between(freq[mask], np.maximum(lo[mask, channel], 1e-12),
                                  np.maximum(hi[mask, channel], 1e-12), color=color, alpha=.10, linewidth=0)
    if handles:
        fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(.5, .995 if compact else .895), ncols=3, frameon=False, fontsize=9)
    else:
        axes[0, 0].text(.5, .5, "Sin tramos de este movimiento", transform=axes[0, 0].transAxes, ha="center")
    for i, axis in enumerate(axes.flat):
        style(axis)
        if i < 2:
            axis.set_ylim(bottom=0)
            if all_times and max(all_times) > min(all_times):
                axis.set_xlim(min(all_times), max(all_times))
            axis.set_xlabel("Tiempo respecto al pico de giro [s]" if data["discrete"] else "Tiempo dentro del ejemplo [s]", fontsize=9)
        else:
            axis.set_yscale("log")
            axis.set_xlim(0, 40)
            axis.set_xlabel("Frecuencia [Hz]", fontsize=9)
    axes[0, 0].set(title="Aceleración · |a|", ylabel="g")
    axes[0, 1].set(title="Velocidad angular · |ω|", ylabel="°/s")
    axes[1, 0].set(title="Espectro de aceleración · suma de ejes", ylabel="PSD [g²/Hz]")
    axes[1, 1].set(title="Espectro de giro · suma de ejes", ylabel="PSD [(°/s)²/Hz]")
    if compact:
        for axis in axes.flat:
            axis.title.set_fontsize(10)
            axis.xaxis.label.set_fontsize(8)
            axis.yaxis.label.set_fontsize(8)
            axis.tick_params(labelsize=8)
    spectral_n = " · ".join(f'{player_info(p)[0]} n={v["n_psd"]}' for p, v in data["players"].items() if v["n_events"])
    method = ("Arriba: mediana y banda P25–P75; soporte de ≥50 % de los tramos válidos (≥2 muestras).\n"
              "Abajo: espectro local en recortes de 0,30 s que incluyen el máximo de giro; resolución ≈3,23 Hz. No es una ventana recomendada para clasificar."
              if data["discrete"] else
              "Arriba: un ejemplo representativo; no se intenta sincronizar acciones de una actividad continua.\n"
              "Abajo: mediana y P25–P75 de recortes de 2 s sin solapamiento dentro de las etiquetas; resolución ≈0,50 Hz.")
    if not compact:
        fig.text(.085, .035, method + f"\nEspectros usados: {spectral_n}. PSD: Hann, media restada por eje, rejilla de 100 Hz; solo se muestran 0–40 Hz.",
                 fontsize=8, color="#435169", linespacing=1.5)
    return axes


def draw_durations(fig, dataset, label, player=None, candidate=None):
    fig.clear()
    box, cdf = fig.subplots(1, 2)
    fig.subplots_adjust(left=.075, right=.98, bottom=.31, top=.78, wspace=.23)
    fig.suptitle(f"{LABELS[label]} · duraciones agrupadas por jugador", y=.97, fontsize=17, weight="bold")
    fig.text(.5, .895, "Todas las capturas juntas por jugador · cada punto es un tramo etiquetado · sin normalizar la duración",
             ha="center", fontsize=10, color="#435169")
    rows = [r for r in statistics_rows(dataset, player) if r["label"] == label]
    names = []
    for position, row in enumerate(rows, 1):
        p = row["player"]
        values = np.sort([s.duration for s in dataset.events if s.player == p and s.label == label])
        name, level, color = player_info(p)
        names.append(f"{name}\n{level} · n={len(values)}")
        artist = box.boxplot(values, positions=[position], widths=.4, whis=(0, 100), showfliers=False,
                             patch_artist=True, medianprops={"color": "#182f44", "linewidth": 2})
        artist["boxes"][0].set(facecolor=color, alpha=.18)
        box.scatter(position + np.random.default_rng(42).uniform(-.1, .1, len(values)), values, s=22, alpha=.7, color=color, zorder=3)
        cdf.step(np.r_[0, values], np.r_[0, np.arange(1, len(values)+1)/len(values)*100], where="post", color=color, lw=2.2, label=name)
    box.set_xticks(np.arange(1, len(names)+1), names, fontsize=9)
    for axis in (box, cdf):
        style(axis)
    box.set(title="Todos los tramos · caja P25–P75", ylabel="Duración [s]", ylim=(0, None))
    cdf.set(title="Porcentaje que cabe por duración", xlabel="Duración [s]", ylabel="Tramos acumulados [%]", ylim=(0, 103))
    cdf.set_xlim(left=0)
    for pct in (90, 95):
        cdf.axhline(pct, color="#b4bec8", lw=.6, ls=":")
    if rows:
        cdf.legend(frameon=False, loc="lower right", fontsize=9)
    if candidate is not None:
        box.axhline(candidate, color="#475b73", ls="--", lw=1)
        cdf.axvline(candidate, color="#475b73", ls="--", lw=1)
    table_axis = fig.add_axes([.09, .07, .82, .13])
    table_axis.axis("off")
    if rows:
        cells = [[player_info(r["player"])[0], r["n"], *[f'{r[k]:.3f}' for k in ("p50", "p90", "p95", "max")], r["singletons"]] for r in rows]
        tab = table_axis.table(cellText=cells, colLabels=["Jugador", "Tramos", "Mediana [s]", "P90 [s]", "P95 [s]", "Máx. [s]", "1 muestra"], loc="center", cellLoc="center")
        tab.auto_set_font_size(False)
        tab.set_fontsize(9)
        tab.scale(1, 1.3)
        for (row, col), cell in tab.get_celld().items():
            cell.set_edgecolor("#d9e1e9")
            if row == 0:
                cell.set_facecolor("#eef2f6")
    fig.text(.075, .018,
             "Duración: soporte de las etiquetas; se conservan y señalan los tramos de una muestra. "
             + ("Manejo/reposo son actividades continuas, no un único gesto que deba caber entero." if label not in DISCRETE else "P90/P95 son referencias; el salto de las ventanas y la mezcla de etiquetas también importan."),
             fontsize=8, color="#435169")
    return box, cdf, table_axis


def draw_player_durations(fig, dataset, player, candidate=None, compact=False):
    """Una figura por jugador con todos sus tipos de movimiento juntos."""
    fig.clear()
    axes = fig.subplots(1, 2)
    if not compact:
        fig.subplots_adjust(left=.075, right=.985, bottom=.33, top=.78, wspace=.23)
    name, level, color = player_info(player)
    if not compact:
        fig.suptitle(f"{name} · duración de todos los movimientos", y=.97, fontsize=18, weight="bold")
        fig.text(.5, .89, f"{level.capitalize()} · {len(dataset.selected(player))} CSV agrupados · cada punto es un tramo etiquetado",
                 ha="center", fontsize=11, color="#435169")
    rows = statistics_rows(dataset, player)
    for axis, labels, title in zip(axes, (DISCRETE, ("manejo", "reposo")),
                                   (f"{name} · pase, recepción y tiro", f"{name} · manejo y reposo")):
        names = []
        for label in labels:
            values = [s.duration for s in dataset.events if s.player == player and s.label == label]
            if not values:
                continue
            pos = len(names)+1
            names.append(f"{LABELS[label]}\nn={len(values)}")
            artist = axis.boxplot(values, positions=[pos], widths=.4, whis=(0, 100), showfliers=False,
                                  patch_artist=True, medianprops={"color": "#182f44", "linewidth": 2})
            artist["boxes"][0].set(facecolor=color, alpha=.18)
            axis.scatter(pos+np.random.default_rng(42).uniform(-.11, .11, len(values)), values, s=22, alpha=.7, color=color, zorder=3)
        axis.set_xticks(np.arange(1, len(names)+1), names, fontsize=9)
        axis.set(title=title, ylabel="Duración [s]", ylim=(0, None))
        style(axis)
        if candidate is not None:
            axis.axhline(candidate, color="#475b73", ls="--", lw=1)
        if not names:
            axis.text(.5, .5, "Sin tramos etiquetados", transform=axis.transAxes, ha="center")
    if not compact:
        tab_axis = fig.add_axes([.09, .065, .82, .18])
        tab_axis.axis("off")
        if rows:
            cells = [[LABELS[r["label"]], r["n"], *[f'{r[k]:.3f}' for k in ("p50", "p90", "p95", "max")], r["singletons"]] for r in rows]
            tab = tab_axis.table(cellText=cells, colLabels=["Movimiento", "Tramos", "Mediana [s]", "P90 [s]", "P95 [s]", "Máx. [s]", "1 muestra"], loc="center", cellLoc="center")
            tab.auto_set_font_size(False)
            tab.set_fontsize(9)
            tab.scale(1, 1.3)
            for (row, col), cell in tab.get_celld().items():
                cell.set_edgecolor("#d9e1e9")
                if row == 0:
                    cell.set_facecolor("#eef2f6")
        fig.text(.075, .016, "Escalas distintas para gestos puntuales y actividades continuas. Caja P25–P75; línea mediana; bigotes mín./máx.\n"
                 "La duración de todo un tramo de manejo/reposo no fija la longitud de una ventana. Se conservan y señalan las etiquetas de una muestra.",
                 fontsize=8, color="#435169")
    return axes


def export_profiles(dataset, output, player=None):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    original_hashes = {c.path.name: c.digest for c in dataset.captures}
    for cap in dataset.captures:
        if hashlib.sha256(cap.path.read_bytes()).hexdigest() != cap.digest:
            raise ValueError(f"Cambió {cap.path.name}; recarga el dataset.")
    excerpts = []
    for label in ORDER:
        data = movement_data(dataset, label, player)
        excerpts.extend(data["excerpts"])
        fig = Figure(figsize=(13, 9.5))
        draw_movement(fig, data)
        fig.savefig(output / f"{label}_alineado_espectro.png", dpi=170, facecolor="white")
        fig.savefig(output / f"{label}_alineado_espectro.svg", facecolor="white")
        fig = Figure(figsize=(12, 7))
        draw_durations(fig, dataset, label, player)
        fig.savefig(output / f"{label}_duraciones.png", dpi=170, facecolor="white")
    players = [player] if player is not None else dataset.players
    for p in players:
        fig = Figure(figsize=(12, 7.5))
        draw_player_durations(fig, dataset, p)
        fig.savefig(output / f"{p.lower()}_ventanas_tiempo.png", dpi=170, facecolor="white")
    write_rows(output / "resumen_duraciones.csv", statistics_rows(dataset, player))
    write_rows(output / "tramos_agrupados.csv", (segment_row(s) for s in dataset.events if player is None or s.player == player))
    write_rows(output / "recortes_espectrales.csv", excerpts)
    methods = {
        "sha256": original_hashes, "player_filter": player, "grouping": "Todos los CSV por jugador; no se concatenan señales ni se cruzan etiquetas/huecos.",
        "temporal_alignment": "Pase/recepcion/tiro: máximo de norma de giro dentro de cada etiqueta. Rejilla 100 Hz, sin estirar duración. Mediana/P25/P75 con soporte >=50% de tramos válidos. La aceleración temporal incluye gravedad.",
        "spectrum": "Suma de PSD por eje (no PSD de la norma), periodograma Hann, detrend constant, densidad. Interpolación temporal lineal a 100 Hz; frecuencias mostradas >0 y <=40 Hz. No normaliza amplitudes.",
        "discrete_excerpt": "0.30 s dentro de la etiqueta, incluyendo máximo de giro; 31 puntos; delta f=100/31 Hz. Los tramos más cortos no aportan espectro. No se usa zero-padding ni se interpreta la interpolación como mejora de resolución.",
        "continuous_excerpt": "Recortes no solapados de 2.0 s dentro de manejo/reposo: 201 puntos; delta f=100/201 Hz. Cada recorte pesa igual; los tramos largos aportan más recortes. Ejemplo temporal con RMS de giro más cercano a mediana, sin sincronizar ciclos.",
        "limitations": "Comparación exploratoria con muestreo irregular interpolado. Resolución espectral gruesa en gestos breves. Restar la media no elimina toda contribución de gravedad por cambio de orientación. Diferencias por jugador no aíslan experiencia. No representa una ventana óptima de clasificación.",
        "source": "https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.periodogram.html",
    }
    (output / "metodo_y_fuentes.json").write_text(json.dumps(methods, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    lines = ["# Movimientos y duraciones por jugador", "",
             "Cada figura agrupa todas las capturas de cada jugador. Los originales se conservan. Se distingue la forma temporal del movimiento de su espectro en frecuencias.", "",
             "| Movimiento | Señal alineada y espectro | Duraciones por jugador |", "| --- | --- | --- |"]
    for label in ORDER:
        lines.append(f"| {LABELS[label]} | [PNG]({label}_alineado_espectro.png) · [SVG]({label}_alineado_espectro.svg) | [Distribución]({label}_duraciones.png) |")
    lines += ["", "## Todas las duraciones de cada jugador", ""]
    for p in players:
        lines.append(f'- [{player_info(p)[0]} · pase, recepción, tiro, manejo y reposo]({p.lower()}_ventanas_tiempo.png)')
    lines += ["", "## Lectura", "",
              "- Pase/recepción/tiro: pico de giro en t=0, tiempo real en segundos. Línea mediana y banda P25–P75; se dibujan donde al menos la mitad de los tramos del jugador tienen datos. No se estiran ni normalizan las amplitudes.",
              "- Manejo/reposo: ejemplo temporal representativo de 2 s; son actividades continuas, sin un impacto común que permita alinear sus ciclos.",
              "- Espectros: mediana/P25/P75 de PSD de los tres ejes con media restada. Los gestos puntuales usan recortes iguales de 0,30 s que incluyen el máximo de giro; resolución real aproximada de 3,23 Hz. Manejo/reposo usan recortes iguales de 2 s, resolución 0,50 Hz. No son tamaños recomendados para un clasificador.",
              "- Se interpola a 100 Hz para comparar en una rejilla uniforme y se muestra 0–40 Hz. El análisis espectral es exploratorio: no se atribuye más resolución a la interpolación. No se unen finales e inicios de CSV.",
              "- Las duraciones agrupan los tramos originales por jugador, incluyendo el caso de una sola muestra señalado en la tabla. El máximo no se usa como regla automática para decidir ventanas.",
              "- Cada tramo puntual pesa igual en su mediana; para manejo/reposo cada recorte de 2 s pesa igual. La aceleración temporal incluye gravedad; restar una media por eje no elimina toda la gravedad debida a cambios de orientación.",
              "- Carlos iniciado y César/Luismi avanzados según Diego. Con tres jugadores no se aísla la experiencia de la lateralidad o de la sujeción del sensor.", "",
              "Método: [periodograma de SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.periodogram.html). Detalle y hashes en `metodo_y_fuentes.json`; trazabilidad en `tramos_agrupados.csv` y `recortes_espectrales.csv`.", ""]
    (output / "README.md").write_text("\n".join(lines), encoding="utf-8")
    for cap in dataset.captures:
        if hashlib.sha256(cap.path.read_bytes()).hexdigest() != cap.digest:
            raise ValueError("El dataset cambió durante la exportación; vuelve a generar las figuras.")
