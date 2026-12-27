"""Explorador local de duraciones y ventanas de los CSV de IoH."""
import argparse
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import tkinter.font as tkfont

import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import Patch

from modelo import (Dataset, LABELS, DISCRETE, player_info, statistics_rows,
                    simulate, candidates, export_analysis)
from perfiles import movement_data, draw_movement, draw_player_durations, export_profiles


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_DATASET = ROOT / "doc" / "pre-dataset"


def number(value, suffix=""):
    return "—" if value is None else f"{value:.1f}{suffix}"


def table(parent, columns, height=8):
    frame = ttk.Frame(parent)
    frame.pack(fill="both", expand=True)
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", height=height, selectmode="browse")
    for key, title, width in columns:
        tree.heading(key, text=title)
        tree.column(key, width=width, minwidth=45, anchor="w" if key in ("player", "label", "file") else "e")
    y = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    x = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=y.set, xscrollcommand=x.set)
    tree.grid(row=0, column=0, sticky="nsew")
    y.grid(row=0, column=1, sticky="ns")
    x.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    tree.tag_configure("selected", background="#e6edf5")
    tree.tag_configure("warning", foreground="#9b4814")
    return tree


def replace(tree, rows):
    tree.delete(*tree.get_children())
    for iid, values, tags in rows:
        tree.insert("", "end", iid=str(iid), values=values, tags=tags)


def axes_style(axis):
    axis.spines[["right", "top"]].set_visible(False)
    axis.spines[["left", "bottom"]].set_color("#aeb9c4")
    axis.grid(axis="y", color="#e0e6eb", lw=.7)
    axis.set_axisbelow(True)
    axis.tick_params(labelsize=9)


class App:
    def __init__(self, root, folder=DEFAULT_DATASET):
        self.root, self.dataset, self.result = root, None, None
        self.folder = Path(folder)
        self.settings = (2., .5, .8)
        self.evaluated_player = None
        self.event_index = {}
        self.comparison = []
        self.profile_cache = {}
        root.title("IoH · Analizador de ventanas")
        root.geometry(f"{min(1260, root.winfo_screenwidth()-80)}x{min(900, root.winfo_screenheight()-100)}")
        root.minsize(1000, 680)
        style = ttk.Style(root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
            tkfont.nametofont(name).configure(family="Segoe UI", size=10)
        style.configure("Title.TLabel", font=("Segoe UI", 17, "bold"))
        style.configure("Treeview", rowheight=23, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

        header = ttk.Frame(root, padding=(14, 10, 14, 5))
        header.pack(fill="x")
        ttk.Label(header, text="Analizador de ventanas", style="Title.TLabel").pack(side="left")
        ttk.Button(header, text="Elegir dataset…", command=self.choose_folder).pack(side="right")
        ttk.Button(header, text="Recargar", command=self.load).pack(side="right", padx=6)
        self.export_button = ttk.Button(header, text="Exportar análisis", command=self.export)
        self.export_button.pack(side="right")
        self.dataset_text = tk.StringVar(value="Cargando dataset…")
        ttk.Label(root, textvariable=self.dataset_text, padding=(14, 0, 14, 5)).pack(fill="x")

        controls = ttk.Frame(root, padding=(14, 3, 14, 8))
        controls.pack(fill="x")
        ttk.Label(controls, text="Jugador").pack(side="left")
        self.player_var = tk.StringVar(value="Todos")
        self.player_box = ttk.Combobox(controls, textvariable=self.player_var, state="readonly", width=12, values=["Todos"])
        self.player_box.pack(side="left", padx=(5, 15))
        self.player_box.bind("<<ComboboxSelected>>", lambda e: self.evaluate())
        ttk.Label(controls, text="Gesto para gráficas y revisión").pack(side="left")
        self.gesture_var = tk.StringVar(value="Tiro")
        self.gesture_box = ttk.Combobox(controls, textvariable=self.gesture_var, state="readonly", width=13,
                                      values=[v for k, v in LABELS.items() if k != "undefined"])
        self.gesture_box.pack(side="left", padx=5)
        self.gesture_box.bind("<<ComboboxSelected>>", lambda e: self.refresh_views())

        controls2 = ttk.Frame(root, padding=(14, 0, 14, 8))
        controls2.pack(fill="x")
        self.length = tk.StringVar(value="2.00")
        self.overlap = tk.StringVar(value="50")
        self.threshold = tk.StringVar(value="80")
        for label, variable, lo, hi, step in (
            ("Ventana [s]", self.length, .25, 4, .05),
            ("Solapamiento [%]", self.overlap, 0, 90, 5),
            ("Etiqueta mínima [%]", self.threshold, 50, 100, 5),
        ):
            ttk.Label(controls2, text=label).pack(side="left")
            spin = ttk.Spinbox(controls2, textvariable=variable, from_=lo, to=hi, increment=step, width=6)
            spin.pack(side="left", padx=(5, 14))
            spin.bind("<Return>", lambda e: self.evaluate())
        self.evaluate_button = ttk.Button(controls2, text="Evaluar ventanas", command=self.evaluate)
        self.evaluate_button.pack(side="left")
        self.config_text = tk.StringVar()
        ttk.Label(root, textvariable=self.config_text, padding=(14, 0, 14, 8), foreground="#485e72").pack(fill="x")

        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=12)
        self.duration_tab = ttk.Frame(self.tabs, padding=8)
        self.movement_tab = ttk.Frame(self.tabs, padding=4)
        self.window_tab = ttk.Frame(self.tabs, padding=8)
        self.review_tab = ttk.Frame(self.tabs, padding=8)
        self.guide_tab = ttk.Frame(self.tabs, padding=12)
        for frame, name in ((self.movement_tab, "Movimiento y espectro"),
                            (self.duration_tab, "Duraciones por jugador"), (self.window_tab, "Probar ventanas"),
                            (self.review_tab, "Revisar tramos"), (self.guide_tab, "Cómo decidir")):
            self.tabs.add(frame, text=name)
        self.build_duration()
        self.movement_note = tk.StringVar()
        ttk.Label(self.movement_tab, textvariable=self.movement_note, wraplength=1100,
                  padding=(8, 3), font=("Segoe UI", 9)).pack(side="bottom", fill="x")
        self.movement_fig = Figure(figsize=(12, 8.5))
        self.movement_canvas = FigureCanvasTkAgg(self.movement_fig, self.movement_tab)
        self.movement_canvas.get_tk_widget().pack(fill="both", expand=True)
        self.build_windows()
        self.build_review()
        self.build_guide()
        self.status = tk.StringVar(value="Listo")
        ttk.Label(root, textvariable=self.status, padding=(14, 6, 14, 9)).pack(side="bottom", fill="x", before=self.tabs)
        self.root.after_idle(self.load)

    @property
    def player(self):
        return self.evaluated_player

    @property
    def gesture(self):
        return next(key for key, name in LABELS.items() if name == self.gesture_var.get())

    def build_duration(self):
        self.reference = tk.StringVar()
        ttk.Label(self.duration_tab, textvariable=self.reference, wraplength=1100).pack(fill="x", pady=(0, 5))
        panes = ttk.Panedwindow(self.duration_tab, orient="vertical")
        panes.pack(fill="both", expand=True)
        plot = ttk.Frame(panes, height=260)
        stats = ttk.Frame(panes, height=240)
        panes.add(plot, weight=3)
        panes.add(stats, weight=2)
        self.duration_fig = Figure(figsize=(10.5, 3.2), layout="constrained")
        self.duration_canvas = FigureCanvasTkAgg(self.duration_fig, plot)
        self.duration_canvas.get_tk_widget().pack(fill="both", expand=True)
        ttk.Label(stats, text="Resumen de TODOS los gestos del jugador elegido · segundos de soporte etiquetado · desviación muestral",
                  padding=(0, 5)).pack(anchor="w")
        holder = ttk.Frame(stats)
        holder.pack(fill="both", expand=True)
        self.stats_tree = table(holder, [("player", "Jugador", 90), ("label", "Movimiento", 90),
            ("n", "Tramos", 55), ("min", "Mín.", 65), ("mean", "Media", 65), ("p50", "Mediana", 70),
            ("p90", "P90", 65), ("p95", "P95", 65), ("max", "Máx.", 65), ("std", "Desv.", 65),
            ("singletons", "1 muestra", 75)])
        self.stats_tree.bind("<Double-1>", self.select_stats)

    def build_windows(self):
        self.window_summary = tk.StringVar()
        ttk.Label(self.window_tab, textvariable=self.window_summary, wraplength=1100).pack(fill="x", pady=(0, 8))
        panes = ttk.Panedwindow(self.window_tab, orient="vertical")
        panes.pack(fill="both", expand=True)
        detail = ttk.Frame(panes, padding=(0, 0, 0, 5))
        compare = ttk.Frame(panes, padding=(0, 5, 0, 0))
        panes.add(detail, weight=1)
        panes.add(compare, weight=1)
        ttk.Label(detail, text="Configuración evaluada · desglose por jugador y movimiento").pack(anchor="w")
        holder = ttk.Frame(detail)
        holder.pack(fill="both", expand=True, pady=5)
        self.coverage_tree = table(holder, [("player", "Jugador", 95), ("label", "Movimiento", 105),
            ("n", "Tramos", 65), ("fits", "Cabe por duración", 135),
            ("contained", "Completo en la rejilla", 150), ("accepted", "Completo + su clase", 155),
            ("windows", "Ventanas de su clase", 150)])
        ttk.Label(detail, text="Manejo/reposo: se cuentan ventanas; no se exige contener toda la actividad. «Completo + su clase» depende del umbral de etiqueta.",
                  wraplength=1100).pack(anchor="w", pady=(0, 10))
        ttk.Label(compare, text="Comparar tamaños · doble clic para evaluar uno · mismo solapamiento y umbral").pack(anchor="w")
        holder2 = ttk.Frame(compare)
        holder2.pack(fill="both", expand=True, pady=5)
        self.candidate_tree = table(holder2, [("length", "Ventana [s]", 85), ("windows", "Ventanas", 75),
            ("mixed", "Mixtas [%]", 85), ("background", "Sin etiqueta [%]", 115),
            ("contained", "Completos [%]¹", 110), ("accepted", "Completos + clase [%]¹", 160),
            ("pase", "Nº pase", 75), ("recepcion", "Nº recepc.", 80), ("tiro", "Nº tiro", 75)])
        self.candidate_tree.bind("<Double-1>", self.choose_candidate)
        ttk.Label(compare, text="¹ Media entre grupos jugador×pase/recepción/tiro, dando el mismo peso a cada grupo con datos. No es precisión de un clasificador.",
                  wraplength=1100).pack(anchor="w")

    def build_review(self):
        self.review_text = tk.StringVar(value="Elige un tramo para ver su señal y una ventana de la rejilla evaluada.")
        ttk.Label(self.review_tab, textvariable=self.review_text, wraplength=1100).pack(fill="x", pady=(0, 5))
        holder = ttk.Frame(self.review_tab, height=155)
        holder.pack(fill="x")
        holder.pack_propagate(False)
        self.event_tree = table(holder, [("player", "Jugador", 80), ("label", "Movimiento", 90),
            ("start", "Inicio [s]", 80), ("duration", "Duración [s]", 90), ("n", "Muestras", 70),
            ("a", "Pico |a| [g]", 85), ("w", "Pico |ω| [°/s]", 100), ("file", "Captura / incidencia", 300)])
        self.event_tree.bind("<<TreeviewSelect>>", lambda e: self.draw_event())
        plot = ttk.Frame(self.review_tab)
        plot.pack(fill="both", expand=True, pady=(8, 0))
        self.event_fig = Figure(figsize=(10.5, 3.5), layout="constrained")
        self.event_canvas = FigureCanvasTkAgg(self.event_fig, plot)
        self.event_canvas.get_tk_widget().pack(fill="both", expand=True)

    def build_guide(self):
        text = tk.Text(self.guide_tab, wrap="word", borderwidth=0, background="#f4f4f4", font=("Segoe UI", 11), padx=15, pady=12)
        scroll = ttk.Scrollbar(self.guide_tab, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)
        text.insert("1.0", "CÓMO TOMAR LA DECISIÓN\n\n"
            "1. Empieza por las duraciones de pase, recepción y tiro de CADA jugador.\n"
            "La media es sensible a los tramos largos. La mediana describe el centro. P90/P95 indican el tiempo bajo el que queda el 90/95 % de los tramos. El máximo sirve para revisar casos extremos; no tiene por qué fijar el tamaño de todas las ventanas.\n\n"
            "2. Prueba tamaños comunes y distintos solapamientos.\n"
            "Un gesto de 0,7 s puede quedar partido entre dos ventanas de 1 s. «Cabe por duración» no basta: mira «Completo en la rejilla». El solapamiento reduce estos cortes, a costa de más ventanas correlacionadas.\n\n"
            "3. Comprueba cuánto mezclas clases.\n"
            "«Etiqueta mínima» es la proporción temporal mínima de una clase dentro de una ventana. Si ninguna clase llega al umbral, o hay empate, la ventana es mixta. Sin etiqueta (undefined) también participa. Una ventana larga puede contener todo el pase y mucho fondo: el pase ya no será su clase dominante. Esta herramienta simula esa regla; otras reglas de etiquetado darían otro resultado.\n\n"
            "4. Trata manejo y reposo como actividades continuas.\n"
            "Un tramo de 20 s de manejo contiene muchas acciones. No significa que la ventana deba ser de 20 s. Revisa cuántas ventanas de manejo quedan aceptadas y su señal, sin exigir que quepa todo el tramo.\n\n"
            "5. Revisa los extremos y compara sin perder jugadores.\n"
            "En «Revisar tramos» aparecen primero los más largos. Se muestran picos de aceleración y giro para inspeccionar señales; esos picos no son duraciones ni fijan automáticamente una ventana. Un tramo de una muestra se señala, pero se conserva en las estadísticas y la simulación. No se corrigen etiquetas automáticamente.\n\n"
            "6. Decide una candidata y después valídala entrenando.\n"
            "Para un clasificador de ventana fija, la longitud suele ser común: no conocemos el gesto antes de clasificarlo. Compara dos o tres candidatas con validación por jugador/captura, latencia y métricas de clasificación. Este programa mide distribución y cobertura de etiquetas, no precisión. No mezcles ventanas solapadas de una misma captura entre entrenamiento y test.\n\n"
            "CÓMO SE MIDE EL TIEMPO\n\n"
            "Se usa el reloj de la XIAO. Cada muestra conserva su etiqueta hasta la siguiente; al final del archivo o de un bloque se añade un intervalo mediano estimado. Por ello, las duraciones tienen aproximadamente un intervalo más que las gráficas anteriores (última muestra menos primera). Los huecos >5 veces la mediana separan bloques. No se cruzan archivos ni huecos, ni se rellenan ventanas incompletas.\n\n"
            "LÍMITES DE ESTE DATASET\n\n"
            "Carlos iniciado y César/Luismi avanzados según confirmación de Diego. Solo hay un iniciado y dos avanzados: la experiencia no queda aislada. La lateralidad y los desprendimientos del sensor de Luismi también pueden influir. Las etiquetas son tramos revisados, no tiempos físicos de impacto validados por vídeo. La aceleración incluye gravedad.\n\n"
            "USO\n\n"
            "Cambia los parámetros y pulsa «Evaluar ventanas». Doble clic en un tamaño de la comparativa para seleccionarlo. Cambiar jugador recalcula el análisis; cambiar gesto actualiza las gráficas y el inventario. «Exportar análisis» guarda CSV, configuración y hashes del dataset; no modifica las capturas.")
        text.configure(state="disabled")

    def choose_folder(self):
        folder = filedialog.askdirectory(parent=self.root, initialdir=self.folder, title="Carpeta con los CSV reetiquetados")
        if folder:
            self.load(Path(folder))

    def load(self, folder=None):
        folder = self.folder if folder is None else Path(folder)
        self.status.set("Leyendo las capturas…")
        self.root.update_idletasks()
        try:
            settings = self.read_settings()
            dataset = Dataset.load(folder)
            player = self.player if self.player in dataset.players else None
            result = simulate(dataset, *settings, player=player)
            comparison = candidates(dataset, settings[1], settings[2], player)
        except (ValueError, OSError) as error:
            self.status.set("No se pudo cargar el dataset.")
            messagebox.showerror("No se pudo analizar", str(error), parent=self.root)
            return
        self.dataset, self.folder = dataset, folder
        self.profile_cache.clear()
        self.settings, self.result, self.comparison = settings, result, comparison
        self.evaluated_player = player
        self.player_box.configure(values=["Todos", *dataset.players])
        self.player_var.set(player or "Todos")
        singletons = sum(s.n == 1 for s in dataset.events)
        gaps = sum(len(c.blocks)-1 for c in dataset.captures)
        grouped = " / ".join(f"{player_info(p)[0]} {len(dataset.selected(p))} CSV" for p in dataset.players)
        self.dataset_text.set(f"Agrupado por jugador: {grouped} · {len(dataset.events)} tramos · {singletons} de una muestra · {gaps} huecos")
        self.show_configuration()
        self.refresh_views()

    def read_settings(self):
        length = float(self.length.get().replace(",", "."))
        overlap = float(self.overlap.get().replace(",", ".")) / 100
        threshold = float(self.threshold.get().replace(",", ".")) / 100
        if not .25 <= length <= 4 or not 0 <= overlap <= .9:
            raise ValueError("Usa ventanas entre 0,25 y 4 s y solapamiento entre 0 y 90 %.")
        if not .5 <= threshold <= 1:
            raise ValueError("La etiqueta mínima debe estar entre 50 y 100 %.")
        return length, overlap, threshold

    def show_configuration(self):
        length, overlap, threshold = self.settings
        self.config_text.set(f"Evaluado: {length:.2f} s · salto {length*(1-overlap):.3f} s · solapamiento {overlap:.0%} · etiqueta mínima {threshold:.0%}. Cambia valores y pulsa Evaluar para actualizarlos.")

    def evaluate(self):
        if self.dataset is None:
            return
        try:
            length, overlap, threshold = self.read_settings()
            player = None if self.player_var.get() == "Todos" else self.player_var.get()
            result = simulate(self.dataset, length, overlap, threshold, player)
            comparison = candidates(self.dataset, overlap, threshold, player)
        except (ValueError, OverflowError) as error:
            self.player_var.set(self.player or "Todos")
            messagebox.showerror("Revisa los parámetros", str(error), parent=self.root)
            self.status.set("No se ha actualizado: se conserva la última configuración evaluada.")
            return
        self.evaluated_player = player
        self.settings, self.result, self.comparison = (length, overlap, threshold), result, comparison
        self.show_configuration()
        self.refresh_views()

    def refresh_views(self):
        if self.dataset is None or self.result is None:
            return
        stats = statistics_rows(self.dataset, self.player)
        replace(self.stats_tree, [(i, [player_info(r["player"])[0], LABELS[r["label"]], r["n"],
                 *[f'{r[k]:.3f}' for k in ("min", "mean", "p50", "p90", "p95", "max", "std")], r["singletons"]],
                 ("selected",) if r["label"] == self.gesture else ()) for i, r in enumerate(stats)])
        p95 = [r["p95"] for r in stats if r["label"] in DISCRETE]
        self.reference.set(f"Mayor P95 de pase/recepción/tiro entre los grupos elegidos: {max(p95):.3f} s. Es una referencia de duración; no garantiza encaje ni clase dominante."
                           if p95 else "No hay tramos de pase, recepción o tiro en este filtro.")
        self.draw_distributions()
        key = (self.gesture, self.player)
        if key not in self.profile_cache:
            self.profile_cache[key] = movement_data(self.dataset, *key)
        draw_movement(self.movement_fig, self.profile_cache[key], compact=True)
        self.movement_note.set(
            f"{LABELS[self.gesture]} · arriba: alineación al pico de giro (t=0), mediana y P25–P75 con soporte ≥50 %. "
            "Abajo: espectro local de 0,30 s, resolución ≈3,23 Hz; no es una ventana recomendada para clasificar."
            if self.gesture in DISCRETE else
            f"{LABELS[self.gesture]} · arriba: ejemplo representativo de 2 s; los ciclos no se sincronizan. "
            "Abajo: espectro mediano y P25–P75 de todos los recortes de 2 s por jugador, resolución ≈0,50 Hz.")
        self.movement_canvas.draw_idle()
        summary = self.result.summary
        self.window_summary.set(f'{summary["windows"]:,} ventanas · mixtas {number(summary["mixed_pct"], "%")} · sin etiqueta {number(summary["background_pct"], "%")} · gestos completos y aceptados: {number(summary["accepted_macro"], "%")} (media entre grupos)')
        replace(self.coverage_tree, [(i, [player_info(r["player"])[0], LABELS[r["label"]], r["n"],
                number(r["fits_pct"], "%"), number(r["contained_pct"], "%"), number(r["accepted_pct"], "%"), r["assigned_windows"]], ())
                for i, r in enumerate(self.result.groups)])
        replace(self.candidate_tree, [(i, [f'{r["length"]:.2f}', r["windows"], number(r["mixed_pct"]),
                number(r["background_pct"]), number(r["contained_macro"]), number(r["accepted_macro"]),
                *[r[f"windows_{k}"] for k in DISCRETE]], ("selected",) if abs(r["length"]-self.settings[0]) < 1e-8 else ())
                for i, r in enumerate(self.comparison)])
        spans = sorted((s for s in self.dataset.events if s.label == self.gesture and (self.player is None or s.player == self.player)),
                       key=lambda s: s.duration, reverse=True)
        self.event_index = {str(i): s for i, s in enumerate(spans)}
        replace(self.event_tree, [(i, [player_info(s.player)[0], LABELS[s.label], f"{s.start:.3f}", f"{s.duration:.3f}", s.n,
                f"{s.peak_a:.2f}", f"{s.peak_w:.1f}", s.file.split("_2026")[0] + (" · UNA MUESTRA" if s.n == 1 else "")],
                ("warning",) if s.n == 1 else ()) for i, s in enumerate(spans)])
        if spans:
            self.event_tree.selection_set("0")
            self.event_tree.focus("0")
        else:
            self.event_fig.clear()
            self.event_canvas.draw_idle()
            self.review_text.set("No hay tramos de este gesto en el filtro elegido.")
        self.status.set("Análisis actualizado · las capturas se conservan sin cambios.")

    def draw_distributions(self):
        if self.player is not None:
            draw_player_durations(self.duration_fig, self.dataset, self.player, self.settings[0], compact=True)
            self.duration_canvas.draw_idle()
            return
        self.duration_fig.clear()
        cdf, box = self.duration_fig.subplots(1, 2)
        players = [self.player] if self.player is not None else self.dataset.players
        plotted = []
        for p in players:
            values = np.sort([s.duration for s in self.dataset.events if s.player == p and s.label == self.gesture])
            if not len(values):
                continue
            name, level, color = player_info(p)
            cdf.step(np.r_[0, values], np.r_[0, np.arange(1, len(values)+1)/len(values)*100],
                     where="post", color=color, lw=2, label=f"{name} · {level} (n={len(values)})")
            position = len(plotted) + 1
            artists = box.boxplot(values, positions=[position], widths=.4, whis=(0, 100), showfliers=False,
                                  patch_artist=True, medianprops={"color": "#182f44", "linewidth": 2})
            artists["boxes"][0].set(facecolor=color, alpha=.2)
            box.scatter(position + np.random.default_rng(42).uniform(-.12, .12, len(values)), values,
                        s=14, alpha=.65, color=color, zorder=3)
            plotted.append(name)
        for axis in (cdf, box):
            axes_style(axis)
        if plotted:
            cdf.legend(fontsize=8, loc="lower right")
            box.set_xticks(np.arange(1, len(plotted)+1), plotted)
        else:
            cdf.text(.5, .5, "Sin datos para este gesto", transform=cdf.transAxes, ha="center")
        cdf.axvline(self.settings[0], color="#293c50", ls="--", lw=1.2)
        cdf.axhline(95, color="#939fac", ls=":", lw=.8)
        cdf.set(title=f"{LABELS[self.gesture]} · todas las capturas por jugador", xlabel="Duración [s] · raya: ventana evaluada",
                ylabel="Tramos acumulados [%]", ylim=(0, 103))
        cdf.set_xlim(left=0)
        box.axhline(self.settings[0], color="#293c50", ls="--", lw=1.2)
        box.set(title="Duraciones agrupadas por jugador", ylabel="Duración [s]", ylim=(0, None))
        box.set_xlabel("Caja P25–P75 · línea: mediana · bigotes: mín./máx.\nPuntos: tramos individuales", fontsize=9)
        self.duration_canvas.draw_idle()

    def draw_event(self):
        selected = self.event_tree.selection()
        if not selected or selected[0] not in self.event_index:
            return
        s = self.event_index[selected[0]]
        cap = next(c for c in self.dataset.captures if c.path.name == s.file)
        block = cap.blocks[s.block]
        choices = [w for w in self.result.windows if w.file == s.file and w.block == s.block
                   and w.end > s.start and w.start < s.end]
        def rank(w):
            complete = w.start <= s.start+1e-8 and w.end >= s.end-1e-8
            intersection = max(0, min(w.end, s.end)-max(w.start, s.start))
            return (complete and w.assigned == s.label, complete, intersection, -abs((w.start+w.end-s.start-s.end)/2))
        window = max(choices, key=rank) if choices else None
        left = max(block.start, min(s.start, window.start if window else s.start) - .25)
        right = min(block.end, max(s.end, window.end if window else s.end) + .25)
        mask = (cap.time >= left) & (cap.time <= right)
        mod = np.column_stack((np.linalg.norm(cap.values[:, :3], axis=1), np.linalg.norm(cap.values[:, 3:], axis=1)))
        self.event_fig.clear()
        axes = self.event_fig.subplots(2, 1, sharex=True)
        for channel, axis in enumerate(axes):
            axes_style(axis)
            if window:
                axis.axvspan(window.start-s.start, window.end-s.start, color="#62768d", alpha=.12)
                for edge in (window.start, window.end):
                    axis.axvline(edge-s.start, color="#475b73", ls="--", lw=1)
            axis.axvspan(0, s.duration, color="#df9d3e", alpha=.25)
            axis.plot(cap.time[mask]-s.start, mod[mask, channel], color=player_info(s.player)[2], lw=.9)
            axis.set_ylabel("|a| [g]" if channel == 0 else "|ω| [°/s]")
            axis.set_xlim(left-s.start, right-s.start)
        handles = [Patch(color="#df9d3e", alpha=.3, label=f"Tramo: {LABELS[s.label]}")]
        if window:
            handles.append(Patch(color="#62768d", alpha=.2, label="Una ventana de la rejilla"))
        axes[0].legend(handles=handles, loc="upper right", fontsize=8)
        axes[1].set_xlabel("Tiempo respecto al inicio de la etiqueta [s]")
        detail = f"ventana {window.start:.3f}–{window.end:.3f} s → {LABELS.get(window.assigned, 'Mixta')}, dominante {window.purity:.0%}" if window else "sin ventana completa en este bloque"
        self.review_text.set(f"{s.file} · filas de datos {s.first+1}–{s.stop} · tramo {s.duration:.3f} s ({s.n} muestras)\n{detail}. Es una ventana representativa; la cobertura de todas está en Probar ventanas.")
        self.event_canvas.draw_idle()

    def select_stats(self, event=None):
        selected = self.stats_tree.selection()
        if not selected:
            return
        rows = statistics_rows(self.dataset, self.player)
        row = rows[int(selected[0])]
        self.gesture_var.set(LABELS[row["label"]])
        self.refresh_views()

    def choose_candidate(self, event=None):
        selected = self.candidate_tree.selection()
        if selected:
            self.length.set(f'{self.comparison[int(selected[0])]["length"]:.2f}')
            self.evaluate()

    def export(self):
        if self.dataset is None or self.result is None:
            return
        parent = filedialog.askdirectory(parent=self.root, initialdir=self.folder, title="Carpeta donde crear analisis_ventanas")
        if not parent:
            return
        output = Path(parent) / "analisis_ventanas"
        try:
            self.status.set("Exportando las figuras de los cinco movimientos y sus duraciones…")
            self.root.update_idletasks()
            export_analysis(self.dataset, output, *self.settings, player=self.player)
            export_profiles(self.dataset, output / "movimientos_por_jugador", player=self.player)
            self.duration_fig.savefig(output / f"distribucion_{self.gesture}.png", dpi=170)
            if self.event_tree.selection():
                self.event_fig.savefig(output / f"tramo_{self.gesture}.png", dpi=170)
        except (ValueError, OSError) as error:
            messagebox.showerror("No se pudo exportar", str(error), parent=self.root)
            return
        self.status.set(f"Exportado: {output}")
        messagebox.showinfo("Análisis exportado", f"CSV, figuras y configuración guardados en:\n{output}", parent=self.root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--exportar", type=Path, help="Exporta el análisis sin abrir la ventana")
    parser.add_argument("--ventana", type=float, default=2.)
    parser.add_argument("--solapamiento", type=float, default=.5, help="Fracción de 0 a <1")
    parser.add_argument("--umbral", type=float, default=.8, help="Fracción de 0.5 a 1")
    args = parser.parse_args()
    if args.exportar:
        ds = Dataset.load(args.dataset)
        result, compare = export_analysis(ds, args.exportar, args.ventana, args.solapamiento, args.umbral)
        export_profiles(ds, args.exportar / "movimientos_por_jugador")
        print(f"{len(ds.captures)} CSV · {len(ds.events)} tramos · {len(result.windows)} ventanas")
        print("s   mixtas%  completos%  completos+clase%")
        for row in compare:
            print(f'{row["length"]:.2f} {number(row["mixed_pct"]):>8} {number(row["contained_macro"]):>11} {number(row["accepted_macro"]):>17}')
        print(args.exportar.resolve())
        return
    root = tk.Tk()
    App(root, args.dataset)
    root.mainloop()


if __name__ == "__main__":
    main()
