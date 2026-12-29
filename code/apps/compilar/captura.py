"""Entrada de IoH-Captura.exe: prototipo 04, con los CSV en su carpeta de siempre."""
from pathlib import Path
import sys

import imu_terminal

# En code\apps guarda donde lo hace el prototipo. Fuera del repositorio, junto al .exe.
pc = Path(sys.executable).resolve().parents[1] / "prototipos" / "04_ble_imu" / "pc"
if pc.is_dir():
    imu_terminal.APP_DIR = pc
    imu_terminal.SAVE_DIR = pc / "registros"

if __name__ == "__main__":
    raise SystemExit(imu_terminal.run())
