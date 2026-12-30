"""Entrada de IoH-Graficas.exe: con doble clic abre la ventana; desde una terminal
admite además los argumentos de graficar.py."""
import ctypes
from pathlib import Path
import sys

import graficar
import ventana

CARPETA = Path(sys.executable).resolve().parent
graficar.CARPETA = CARPETA
ventana.CARPETA_INICIAL = CARPETA.parents[1] / "doc" / "pre-dataset"


def elegir():
    import tkinter as tk
    from tkinter import filedialog

    inicio = ventana.CARPETA_INICIAL
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    print("Elige uno o varios CSV en la ventana que se ha abierto.")
    nombres = filedialog.askopenfilenames(
        parent=root, title="CSV que quieres graficar", filetypes=[("Capturas CSV", "*.csv")],
        initialdir=inicio if inicio.is_dir() else CARPETA)
    root.destroy()
    if not nombres:
        raise ValueError("No se ha elegido ningún CSV.")
    return [Path(nombre) for nombre in nombres]


graficar.elegir = elegir


def desde_terminal():
    """La consola tiene más procesos que los dos de este .exe: hay una terminal detrás."""
    procesos = (ctypes.c_uint * 8)()
    return ctypes.windll.kernel32.GetConsoleProcessList(procesos, 8) > 2


if __name__ == "__main__":
    argumentos = sys.argv[1:]
    soltados = argumentos and not any(a.startswith("-") for a in argumentos) and not desde_terminal()
    if not argumentos or soltados:  # doble clic, o CSV arrastrados sobre el .exe
        raise SystemExit(ventana.main([Path(a) for a in argumentos]))
    raise SystemExit(graficar.main())
