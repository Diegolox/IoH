"""Ventana para elegir CSV y gráficas, verlas y guardarlas solo si se pide."""
from datetime import datetime
import os
from pathlib import Path
import re
import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox, ttk

import matplotlib
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

import graficar

CARPETA_INICIAL = Path(__file__).resolve().parents[3] / "doc" / "pre-dataset"

# clave: (título, archivo, función que recibe la captura cargada)
GRAFICAS = {
    "movimiento": ("Magnitud del movimiento", "movimiento.png",
                   lambda p, v, t, pc, et: graficar.movimiento(p, v, t, et)),
    "ejes": ("Aceleración y giro por eje", "ejes.png",
             lambda p, v, t, pc, et: graficar.movimiento(p, v, t, et, ejes=True)),
    "aceleracion": ("Aceleración X/Y/Z separada", "aceleracion_xyz.png",
                    lambda p, v, t, pc, et: graficar.aceleracion_por_eje(p, v, t, et)),
    "frecuencia": ("Frecuencia de recepción", "frecuencia_recepcion.png",
                   lambda p, v, t, pc, et: graficar.frecuencia(p, pc)),
}
COMPARACION = "comparacion"
TITULO_COMPARACION = "Comparación de gestos"
ARCHIVO_COMPARACION = "comparacion_gestos.png"


def fecha(path):
    encontrada = re.search(r"_(\d{8}_\d{6})_\d{6}_[0-9a-f]{8}$", path.stem, flags=re.I)
    try:
        return datetime.strptime(encontrada[1], "%Y%m%d_%H%M%S").strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return ""


def carpetas_de_salida(paths, destino):
    """Una subcarpeta por CSV, sin mezclar capturas homónimas de carpetas distintas."""
    usadas, salida = set(), {}
    for path in paths:
        nombre, numero = path.stem, 2
        if nombre.casefold() in usadas:
            nombre = base = f"{path.stem} ({path.parent.name})"
            while nombre.casefold() in usadas:
                nombre, numero = f"{base} {numero}", numero + 1
        usadas.add(nombre.casefold())
        salida[path] = destino / nombre
    return salida


class Barra(NavigationToolbar2Tk):
    toolitems = (
        ("Home", "Vista completa", "home", "home"),
        ("Back", "Vista anterior", "back", "back"),
        ("Forward", "Vista siguiente", "forward", "forward"),
        (None, None, None, None),
        ("Pan", "Mover la gráfica arrastrando", "move", "pan"),
        ("Zoom", "Ampliar una zona arrastrando", "zoom_to_rect", "zoom"),
    )


class Ventana:
    def __init__(self, root, csv=(), carpeta=None):
        self.root = root
        self.escala = root.winfo_fpixels("1i") / 96
        self.csv = {}          # id de la fila: ruta
        self.marcados = set()
        self.cache = {}        # ruta: (mtime, captura o error)
        self.vistas = []       # (clave, ruta o None)
        self.actual = None
        self.pendiente = None
        self.lienzo = self.barra = None
        self.trabajo = None
        self.destino = None
        self.ultima_salida = None

        root.title("IoH · Gráficas")
        ancho = min(self.px(1240), root.winfo_screenwidth() - self.px(40))
        alto = min(self.px(780), root.winfo_screenheight() - self.px(90))
        root.geometry(f"{ancho}x{alto}")
        root.minsize(min(ancho, self.px(940)), min(alto, self.px(620)))
        root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.estilo()
        self.construir()

        carpeta = CARPETA_INICIAL if carpeta is None else carpeta
        if carpeta.is_dir():
            self.agregar(sorted(carpeta.glob("*.csv")), marcar=False)
        if csv:
            self.agregar(csv, marcar=True)
        self.refrescar()

    def px(self, valor):
        return round(valor * self.escala)

    def estilo(self):
        style = ttk.Style(self.root)
        if "vista" in style.theme_names():
            style.theme_use("vista")
        for nombre in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
            tkfont.nametofont(nombre).configure(family="Segoe UI", size=10)
        style.configure("Seccion.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Nota.TLabel", foreground="#485e72", font=("Segoe UI", 9))
        style.configure("Treeview", rowheight=self.px(24), font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def construir(self):
        px = self.px
        self.estado = tk.StringVar(value="Nada se guarda hasta que pulses «Guardar».")
        ttk.Label(self.root, textvariable=self.estado, style="Nota.TLabel",
                  padding=(px(12), px(4))).pack(side="bottom", fill="x")
        panel = ttk.Frame(self.root, padding=(px(12), px(10), px(8), 0), width=px(410))
        panel.pack(side="left", fill="y")
        panel.pack_propagate(False)
        visor = ttk.Frame(self.root, padding=(px(4), px(10), px(12), 0))
        visor.pack(side="left", fill="both", expand=True)
        self.controles = []

        def boton(padre, texto, orden):
            nuevo = ttk.Button(padre, text=texto, command=orden)
            self.controles.append(nuevo)
            return nuevo

        # Guardado: se coloca primero desde abajo para que siempre quede visible.
        guardado = ttk.Frame(panel)
        guardado.pack(side="bottom", fill="x", pady=(px(12), 0))
        ttk.Label(guardado, text="3. Guardar (opcional)", style="Seccion.TLabel").pack(anchor="w")
        fila = ttk.Frame(guardado)
        fila.pack(fill="x", pady=px(4))
        boton(fila, "Elegir carpeta…", self.elegir_destino).pack(side="right")
        self.destino_texto = tk.StringVar(value="Sin carpeta elegida")
        entrada = ttk.Entry(fila, textvariable=self.destino_texto, state="readonly")
        entrada.pack(side="left", fill="x", expand=True, padx=(0, px(6)))
        self.con_resumen = tk.BooleanVar(value=False)
        resumen = ttk.Checkbutton(guardado, variable=self.con_resumen, command=self.actualizar_boton,
                                  text="Añadir resumen con estadísticas (.md)")
        resumen.pack(anchor="w")
        self.controles.append(resumen)
        fila = ttk.Frame(guardado)
        fila.pack(fill="x", pady=(px(6), 0))
        self.boton_guardar = ttk.Button(fila, command=self.guardar)
        self.boton_guardar.pack(side="left", fill="x", expand=True)
        self.boton_abrir = ttk.Button(fila, text="Abrir carpeta", command=self.abrir_salida,
                                      state="disabled")
        self.boton_abrir.pack(side="left", padx=(px(6), 0))

        graficas = ttk.Frame(panel)
        graficas.pack(side="bottom", fill="x", pady=(px(12), 0))
        ttk.Label(graficas, text="2. Gráficas", style="Seccion.TLabel").pack(anchor="w", pady=(0, px(2)))
        self.elegidas = {}
        for clave, titulo in [*((c, g[0]) for c, g in GRAFICAS.items()),
                              (COMPARACION, f"{TITULO_COMPARACION} (todos los CSV marcados)")]:
            variable = tk.BooleanVar(value=clave == "movimiento")
            casilla = ttk.Checkbutton(graficas, text=titulo, variable=variable,
                                      command=lambda c=clave: self.cambiar_grafica(c))
            casilla.pack(anchor="w")
            self.elegidas[clave] = variable
            self.controles.append(casilla)

        ttk.Label(panel, text="1. Archivos CSV", style="Seccion.TLabel").pack(anchor="w")
        fila = ttk.Frame(panel)
        fila.pack(fill="x", pady=px(4))
        boton(fila, "Añadir CSV…", self.elegir_csv).pack(side="left")
        boton(fila, "Añadir carpeta…", self.elegir_carpeta).pack(side="left", padx=px(6))
        boton(fila, "Quitar", self.quitar).pack(side="left")
        fila = ttk.Frame(panel)
        fila.pack(side="bottom", fill="x", pady=(px(4), 0))
        boton(fila, "Marcar todos", lambda: self.marcar_todos(True)).pack(side="left")
        boton(fila, "Desmarcar", lambda: self.marcar_todos(False)).pack(side="left", padx=px(6))
        self.cuenta = tk.StringVar()
        ttk.Label(fila, textvariable=self.cuenta, style="Nota.TLabel").pack(side="right")
        marco = ttk.Frame(panel)
        marco.pack(fill="both", expand=True)
        self.lista = ttk.Treeview(marco, columns=("fecha", "carpeta"), selectmode="extended", height=5)
        for columna, texto, ancho in (("#0", "Captura", 160), ("fecha", "Fecha", 112),
                                      ("carpeta", "Carpeta", 90)):
            self.lista.heading(columna, text=texto, anchor="w")
            self.lista.column(columna, width=px(ancho), minwidth=px(60), stretch=columna != "fecha")
        barra = ttk.Scrollbar(marco, orient="vertical", command=self.lista.yview)
        self.lista.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.lista.pack(side="left", fill="both", expand=True)
        self.lista.tag_configure("marcado", background="#e6edf5")
        self.lista.tag_configure("error", foreground="#9b4814")
        self.lista.bind("<Button-1>", self.pulsar_lista)
        self.lista.bind("<space>", self.alternar_seleccion)
        self.lista.bind("<Delete>", lambda _: self.quitar())

        fila = ttk.Frame(visor)
        fila.pack(fill="x")
        self.anterior = ttk.Button(fila, text="◀", width=3, command=lambda: self.mover(-1))
        self.anterior.pack(side="left")
        self.selector = ttk.Combobox(fila, state="readonly")
        self.selector.pack(side="left", fill="x", expand=True, padx=px(6))
        self.selector.bind("<<ComboboxSelected>>", lambda _: self.ir(self.selector.current()))
        self.siguiente = ttk.Button(fila, text="▶", width=3, command=lambda: self.mover(1))
        self.siguiente.pack(side="left")
        self.zona_barra = ttk.Frame(visor)
        self.zona_barra.pack(side="bottom", fill="x")
        marco = ttk.Frame(visor)
        marco.pack(fill="both", expand=True, pady=(px(8), 0))
        self.desplazar = ttk.Scrollbar(marco, orient="vertical")
        self.desplazar.pack(side="right", fill="y")
        self.zona = tk.Canvas(marco, background="white", highlightthickness=1,
                              highlightbackground="#c5ced8", yscrollcommand=self.desplazar.set)
        self.desplazar.configure(command=self.zona.yview)
        self.zona.pack(side="left", fill="both", expand=True)
        self.zona.bind("<Configure>", lambda _: self.ajustar())
        self.item = None
        self.altura = 0

    # --- Selección de CSV y gráficas ---

    def agregar(self, paths, marcar):
        presentes = {str(path).casefold(): fila for fila, path in self.csv.items()}
        ultima = None
        for path in paths:
            path = Path(path).resolve()
            fila = presentes.get(str(path).casefold())
            if fila is None:
                fila = self.lista.insert("", "end", values=(fecha(path), path.parent.name))
                self.csv[fila] = path
                presentes[str(path).casefold()] = fila
            if marcar:
                self.marcados.add(fila)
            self.pintar_fila(fila)
            ultima = fila
        if ultima and marcar:
            self.lista.see(ultima)
        return ultima

    def pintar_fila(self, fila):
        path = self.csv[fila]
        marcado = fila in self.marcados
        fallo = isinstance(self.cache.get(path, (0, None))[1], Exception)
        texto = f"{'☑' if marcado else '☐'}  {graficar.nombre_corto(path)}"
        etiquetas = [*(["marcado"] if marcado else []), *(["error"] if fallo else [])]
        self.lista.item(fila, text=texto, tags=etiquetas)

    def elegir_csv(self):
        nombres = filedialog.askopenfilenames(
            parent=self.root, title="CSV que quieres graficar",
            filetypes=[("Capturas CSV", "*.csv")], initialdir=self.carpeta_actual())
        if nombres:
            ultima = self.agregar(nombres, marcar=True)
            self.refrescar(ruta=self.csv[ultima])

    def elegir_carpeta(self):
        nombre = filedialog.askdirectory(parent=self.root, title="Carpeta con capturas CSV",
                                         initialdir=self.carpeta_actual(), mustexist=True)
        if not nombre:
            return
        encontrados = sorted(Path(nombre).glob("*.csv"))
        if encontrados:
            self.lista.see(self.agregar(encontrados, marcar=False))
            self.estado.set(f"{len(encontrados)} CSV en «{Path(nombre).name}». Marca los que quieras.")
            self.refrescar()
        else:
            messagebox.showinfo("Sin CSV", "Esa carpeta no contiene archivos CSV.", parent=self.root)

    def carpeta_actual(self):
        ultima = list(self.csv.values())[-1].parent if self.csv else CARPETA_INICIAL
        return ultima if ultima.is_dir() else Path.home()

    def pulsar_lista(self, evento):
        # La casilla y el nombre marcan; las otras columnas solo seleccionan.
        fila = self.lista.identify_row(evento.y)
        if (fila and self.lista.identify_column(evento.x) == "#0" and not evento.state & 0x5
                and self.lista.identify_region(evento.x, evento.y) != "separator"):
            self.alternar([fila])

    def alternar_seleccion(self, _):
        self.alternar(self.lista.selection())
        return "break"

    def alternar(self, filas):
        if self.trabajo or not filas:
            return
        marcar = any(fila not in self.marcados for fila in filas)
        for fila in filas:
            (self.marcados.add if marcar else self.marcados.discard)(fila)
            self.pintar_fila(fila)
        self.refrescar(ruta=self.csv[filas[0]] if marcar else None)

    def marcar_todos(self, marcar):
        self.marcados = set(self.csv) if marcar else set()
        for fila in self.csv:
            self.pintar_fila(fila)
        self.refrescar()

    def quitar(self):
        if self.trabajo:
            return
        filas = self.lista.selection()
        if not filas:
            self.estado.set("Selecciona en la lista los CSV que quieras quitar. Los archivos no se borran.")
        for fila in filas:
            self.lista.delete(fila)
            self.marcados.discard(fila)
            self.cache.pop(self.csv.pop(fila), None)
        self.refrescar()

    def cambiar_grafica(self, clave):
        self.refrescar(clave=clave if self.elegidas[clave].get() else None)

    def rutas(self):
        return [self.csv[fila] for fila in self.lista.get_children() if fila in self.marcados]

    def claves(self):
        return [clave for clave, variable in self.elegidas.items() if variable.get()]

    # --- Vista ---

    def refrescar(self, ruta=None, clave=None):
        """Rehace la lista de vistas y conserva la actual, o va a lo recién marcado."""
        rutas, claves = self.rutas(), self.claves()
        por_csv = [c for c in claves if c != COMPARACION]
        self.vistas = [(c, r) for r in rutas for c in por_csv]
        if COMPARACION in claves and rutas:
            self.vistas.append((COMPARACION, None))
        nombres = [graficar.nombre_corto(r) for r in rutas]

        def nombre(r):
            corto = graficar.nombre_corto(r)
            if nombres.count(corto) == 1:
                return corto
            return f"{corto} ({r.parent.name}{', ' + fecha(r) if fecha(r) else ''})"

        self.selector["values"] = [
            TITULO_COMPARACION if c == COMPARACION else f"{nombre(r)} · {GRAFICAS[c][0]}"
            for c, r in self.vistas]
        clave_actual, ruta_actual = self.actual or (None, None)
        deseadas = [(clave or clave_actual, ruta or ruta_actual)]
        if clave == COMPARACION:
            deseadas = [(COMPARACION, None)]
        elif ruta or clave:
            deseadas += [v for v in self.vistas if (ruta and v[1] == ruta) or (clave and v[0] == clave)]
        deseadas += [v for v in self.vistas if v[1] == ruta_actual]
        elegida = next((v for v in deseadas if v in self.vistas), self.vistas[0] if self.vistas else None)
        self.cuenta.set(f"{len(rutas)} de {len(self.csv)} marcados")
        self.actualizar_boton()
        # La comparación depende de todos los marcados, así que se redibuja siempre.
        if elegida != self.actual or elegida is None or elegida[0] == COMPARACION:
            self.actual = elegida
            self.programar()
        self.sincronizar_selector()

    def sincronizar_selector(self):
        indice = self.vistas.index(self.actual) if self.actual else -1
        if indice >= 0:
            self.selector.current(indice)
        else:
            self.selector.set("")
        self.anterior.state(["!disabled" if indice > 0 else "disabled"])
        self.siguiente.state(["!disabled" if 0 <= indice < len(self.vistas) - 1 else "disabled"])

    def ir(self, indice):
        self.actual = self.vistas[indice]
        self.selector.selection_clear()
        self.sincronizar_selector()
        self.programar()

    def mover(self, paso):
        if self.actual and 0 <= self.vistas.index(self.actual) + paso < len(self.vistas):
            self.ir(self.vistas.index(self.actual) + paso)

    def programar(self):
        if self.pendiente is None:
            self.pendiente = self.root.after(20, self.dibujar)

    def cargar(self, path):
        """Captura leída del disco o ValueError/OSError; se relee si el archivo cambia."""
        try:
            version = path.stat().st_mtime_ns
            if self.cache.get(path, (None,))[0] != version:
                try:
                    self.cache[path] = version, graficar.cargar(path)
                except (ValueError, OSError) as error:
                    self.cache[path] = version, error
            resultado = self.cache[path][1]
        except OSError as error:
            self.cache[path] = None, error
            resultado = error
        for fila, ruta in self.csv.items():
            if ruta == path:
                self.pintar_fila(fila)
        if isinstance(resultado, Exception):
            raise ValueError(f"No se puede leer {path.name}: {resultado}")
        return resultado

    def crear(self, clave, path):
        values, t, pc_time, labels = self.cargar(path)
        return self.soltar(GRAFICAS[clave][2](path, values, t, pc_time, labels))

    def crear_comparacion(self, rutas):
        capturas, fallos = [], []
        for path in rutas:
            try:
                values, t, pc_time, labels = self.cargar(path)
                capturas.append((path, values, t, labels, pc_time, None))
            except ValueError as error:
                fallos.append(str(error))
        fig = graficar.comparar(capturas) if capturas else None
        return (self.soltar(fig) if fig is not None else None), fallos

    @staticmethod
    def soltar(fig):
        import matplotlib.pyplot as plt
        plt.close(fig)  # pyplot deja de retenerla; la figura sigue siendo válida
        return fig

    def dibujar(self):
        self.pendiente = None
        self.limpiar()
        if not self.actual:
            self.mensaje("Marca al menos una gráfica." if self.marcados
                         else "Marca en la lista los CSV que quieras ver.")
            return
        clave, path = self.actual
        self.root.configure(cursor="watch")
        self.root.update_idletasks()
        try:
            if clave == COMPARACION:
                fig, fallos = self.crear_comparacion(self.rutas())
                if fallos:
                    self.estado.set(f"{len(fallos)} CSV fuera de la comparación. {fallos[0]}")
                if fig is None:
                    self.mensaje("Los CSV marcados no tienen tramos de gesto etiquetados.")
                    return
                filas = len(fig.axes) // 2
                self.altura = self.px(165) * filas + self.px(60)
            else:
                fig = self.crear(clave, path)
                self.altura = 0
        except ValueError as error:
            self.mensaje(str(error))
            return
        finally:
            self.root.configure(cursor="")
        self.lienzo = FigureCanvasTkAgg(fig, master=self.zona)
        widget = self.lienzo.get_tk_widget()
        self.item = self.zona.create_window(0, 0, anchor="nw", window=widget)
        widget.bind("<MouseWheel>", self.rueda)
        self.barra = Barra(self.lienzo, self.zona_barra, pack_toolbar=False)
        self.barra.pack(fill="x")
        self.zona.yview_moveto(0)
        self.ajustar()

    def rueda(self, evento):
        if self.altura > self.zona.winfo_height():
            self.zona.yview_scroll(-1 if evento.delta > 0 else 1, "units")

    def limpiar(self):
        if self.barra is not None:
            self.barra.destroy()
        self.zona.delete("all")
        if self.lienzo is not None:
            self.lienzo.get_tk_widget().destroy()
        self.lienzo = self.barra = self.item = None
        self.altura = 0

    def mensaje(self, texto):
        self.item = None
        self.zona.create_text(0, 0, text=texto, tags="mensaje", fill="#485e72",
                              font=("Segoe UI", 12), justify="center")
        self.ajustar()

    def ajustar(self):
        ancho, alto = self.zona.winfo_width(), self.zona.winfo_height()
        total = max(alto, self.altura)
        self.zona.coords("mensaje", ancho / 2, alto / 2)
        self.zona.itemconfigure("mensaje", width=max(100, ancho - self.px(80)))
        if self.item is not None:
            self.zona.itemconfigure(self.item, width=ancho, height=total)
        self.zona.configure(scrollregion=(0, 0, ancho, total), yscrollincrement=self.px(60))

    # --- Guardado ---

    def actualizar_boton(self):
        if self.trabajo:
            return
        total = len(self.vistas)
        texto = f"Guardar {total} gráfica{'s' if total != 1 else ''}" if total else "Guardar"
        if self.con_resumen.get():
            texto += " y resumen" if total else " resumen"
        self.boton_guardar.configure(text=texto)
        listo = total or (self.con_resumen.get() and self.marcados)
        self.boton_guardar.state(["!disabled" if listo else "disabled"])

    def elegir_destino(self):
        inicio = self.destino or self.carpeta_actual()
        nombre = filedialog.askdirectory(parent=self.root, title="Dónde guardar las gráficas",
                                         initialdir=inicio)
        if nombre:
            self.destino = Path(nombre)
            self.destino_texto.set(str(self.destino))
        return bool(nombre)

    def guardar(self):
        if self.trabajo:  # el mismo botón cancela mientras guarda
            self.trabajo.close()
            self.terminar("Guardado cancelado. Se conservan los archivos ya escritos.")
            return
        if self.destino is None and not self.elegir_destino():
            return
        rutas, claves, resumen = self.rutas(), self.claves(), self.con_resumen.get()
        carpetas = carpetas_de_salida(rutas, self.destino)
        por_csv = [c for c in claves if c != COMPARACION]
        previstos = [carpetas[r] / GRAFICAS[c][1] for r in rutas for c in por_csv]
        comparacion = None
        if COMPARACION in claves:
            comparacion = (carpetas[rutas[0]] if len(rutas) == 1 else self.destino) / ARCHIVO_COMPARACION
            previstos.append(comparacion)
        if resumen:
            previstos += [carpetas[r] / "resumen.md" for r in rutas]
            if len(rutas) > 1:
                previstos.append(self.destino / "resumen_pruebas.md")
        existentes = sum(path.exists() for path in previstos)
        if existentes and not messagebox.askyesno(
                "Reemplazar archivos", f"Ya existen {existentes} de los {len(previstos)} archivos "
                f"en:\n{self.destino}\n\n¿Quieres reemplazarlos?", icon="warning", parent=self.root):
            return
        for control in self.controles:
            control.state(["disabled"])
        self.boton_abrir.state(["disabled"])
        self.boton_guardar.configure(text="Cancelar")
        self.trabajo = self.guardar_por_pasos(rutas, por_csv, carpetas, comparacion, resumen, len(previstos))
        self.root.after(10, self.avanzar, self.trabajo)

    def avanzar(self, trabajo):
        if trabajo is not self.trabajo:
            return
        try:
            self.estado.set(next(trabajo))
            self.root.after(10, self.avanzar, trabajo)
        except StopIteration as fin:
            hechos, fallos = fin.value
            texto = f"{hechos} archivo{'s' if hechos != 1 else ''} en {self.destino}"
            self.terminar(("Guardado: " if not fallos else f"{len(fallos)} errores. Guardado: ") + texto)
            if fallos:
                messagebox.showwarning("No se ha podido guardar todo", "\n\n".join(fallos[:6]),
                                       parent=self.root)
        except Exception as error:
            self.terminar("El guardado se ha interrumpido.")
            messagebox.showerror("No se ha podido guardar", str(error), parent=self.root)

    def guardar_por_pasos(self, rutas, claves, carpetas, comparacion, resumen, total):
        """Escribe un archivo por paso para que la ventana siga respondiendo."""
        hechos, fallos, capturas = 0, [], []
        for path in rutas:
            nombre = graficar.nombre_corto(path)
            try:
                values, t, pc_time, labels = self.cargar(path)
            except ValueError as error:
                fallos.append(str(error))
                continue
            for clave in claves:
                yield f"Guardando {hechos + 1} de {total}: {nombre} · {GRAFICAS[clave][0]}"
                try:
                    graficar.guardar(self.crear(clave, path), carpetas[path] / GRAFICAS[clave][1], True)
                    hechos += 1
                except (ValueError, OSError) as error:
                    fallos.append(f"{nombre}, {GRAFICAS[clave][0]}: {error}")
            if resumen:
                try:
                    carpetas[path].mkdir(parents=True, exist_ok=True)
                    graficar.guardar_resumen(path, carpetas[path], values, t, pc_time, labels,
                                             figuras=[GRAFICAS[c][1] for c in claves])
                    capturas.append((path, values, t, labels, pc_time, carpetas[path]))
                    hechos += 1
                except OSError as error:
                    fallos.append(f"{nombre}, resumen: {error}")
        try:
            if len(capturas) > 1:
                graficar.guardar_indice(capturas, self.destino)
                hechos += 1
            if comparacion is not None:
                yield f"Guardando {hechos + 1} de {total}: {TITULO_COMPARACION}"
                fig, _ = self.crear_comparacion(rutas)
                if fig is None:
                    fallos.append("Comparación: los CSV marcados no tienen gestos etiquetados.")
                else:
                    graficar.guardar(fig, comparacion, True)
                    hechos += 1
        except OSError as error:
            fallos.append(str(error))
        return hechos, fallos

    def terminar(self, texto):
        self.trabajo = None
        for control in self.controles:
            control.state(["!disabled"])
        self.actualizar_boton()
        self.estado.set(texto)
        self.ultima_salida = self.destino
        if self.destino.is_dir():
            self.boton_abrir.state(["!disabled"])

    def abrir_salida(self):
        try:
            os.startfile(self.ultima_salida)
        except OSError as error:
            messagebox.showerror("No se puede abrir la carpeta", str(error), parent=self.root)

    def cerrar(self):
        if self.trabajo and not messagebox.askyesno(
                "Guardando", "Todavía se están guardando gráficas. ¿Quieres cerrar?", parent=self.root):
            return
        self.root.destroy()


def main(csv=()):
    matplotlib.use("Agg")  # pyplot no abre ventanas propias; las figuras se incrustan aquí
    if os.name == "nt":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    root = tk.Tk()
    Ventana(root, csv)
    root.mainloop()
    return 0


if __name__ == "__main__":
    import sys
    raise SystemExit(main([Path(nombre) for nombre in sys.argv[1:]]))
