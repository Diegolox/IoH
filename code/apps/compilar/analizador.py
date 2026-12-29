"""Entrada de IoH-Analizador-Ventanas.exe: abre por defecto doc\\pre-dataset."""
from pathlib import Path
import sys

import analizar_ventanas

analizar_ventanas.ROOT = Path(sys.executable).resolve().parents[2]
analizar_ventanas.DEFAULT_DATASET = analizar_ventanas.ROOT / "doc" / "pre-dataset"

if __name__ == "__main__":
    analizar_ventanas.main()
