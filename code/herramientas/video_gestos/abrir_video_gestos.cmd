@echo off
setlocal
set "APP=%~dp0"
set "VENV=%LOCALAPPDATA%\IoH\video_gestos\venv"
set "MARCA=%VENV%\instalado.txt"

fc /b "%APP%requirements.txt" "%MARCA%" >nul 2>&1
if not errorlevel 1 goto abrir

echo Primera vez: se instala lo necesario (unos 200 MB). Tarda unos minutos.
set "PY=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if exist "%PY%" goto crear
set "PY=python"
"%PY%" -c "import sys; sys.exit(not (3, 11) <= sys.version_info < (3, 14))"
if errorlevel 1 (
    echo Hace falta Python 3.11, 3.12 o 3.13: https://www.python.org/downloads/
    goto error
)

:crear
"%PY%" -m venv "%VENV%"
if errorlevel 1 goto error
"%VENV%\Scripts\python.exe" -m pip install --only-binary :all: -r "%APP%requirements.txt"
if errorlevel 1 goto error
"%VENV%\Scripts\python.exe" -B -c "import sys; sys.path.insert(0, sys.argv[1]); import app" "%APP%."
if errorlevel 1 goto error
copy /y "%APP%requirements.txt" "%MARCA%" >nul

:abrir
start "" "%VENV%\Scripts\pythonw.exe" "%APP%app.py"
exit /b 0

:error
echo.
echo No se ha podido preparar la aplicacion. Copia el mensaje de arriba.
pause
exit /b 1
