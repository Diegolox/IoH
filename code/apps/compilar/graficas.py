"""Entrada de IoH-Graficas.exe: sin argumentos pide los CSV en un diálogo."""
from pathlib import Path
import sys

import graficar

CARPETA = Path(sys.executable).resolve().parent
graficar.CARPETA = CARPETA


def elegir():
    import tkinter as tk
    from tkinter import filedialog

    inicio = CARPETA.parents[1] / "doc" / "pre-dataset"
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

if __name__ == "__main__":
    codigo = 1
    try:
        codigo = graficar.main()
    except SystemExit as salida:
        codigo = salida.code
    finally:
        if codigo and sys.stdin and sys.stdin.isatty():
            input("Pulsa Enter para cerrar la ventana.")
    raise SystemExit(codigo)
