@echo off
rem Genera los .exe en code\apps. Con un nombre (captura, etiquetador, analizador,
rem graficas o video) compila solo ese. Usa entornos propios, no el Python instalado.
setlocal
set "AQUI=%~dp0"
set "APPS=%AQUI%.."
set "CODE=%AQUI%..\.."
if not defined IOH_COMPILAR set "IOH_COMPILAR=%LOCALAPPDATA%\IoH\compilar"
set "PY=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if defined IOH_PYTHON set "PY=%IOH_PYTHON%"

if not "%~1"=="" (call :%~1 & goto fin)
for %%A in (captura etiquetador analizador graficas video) do call :%%A || goto fin
:fin
if errorlevel 1 (echo. & echo No se ha podido compilar.) else echo Listo: %APPS%
exit /b %errorlevel%

:captura
call :entorno general || exit /b 1
call :exe IoH-Captura general --console --exclude-module IPython --paths "%CODE%\prototipos\04_ble_imu\pc" "%AQUI%captura.py"
exit /b %errorlevel%

:etiquetador
call :entorno general || exit /b 1
call :exe IoH-Etiquetador general --windowed "%CODE%\herramientas\re-etiquetador\re_etiquetador.py"
exit /b %errorlevel%

:analizador
call :entorno general || exit /b 1
call :exe IoH-Analizador-Ventanas general --windowed --hidden-import matplotlib.backends.backend_svg --exclude-module IPython --paths "%CODE%\herramientas\analizar_ventanas" --paths "%CODE%\herramientas\graficar" "%AQUI%analizador.py"
exit /b %errorlevel%

:graficas
call :entorno general || exit /b 1
call :exe IoH-Graficas general --console --hide-console hide-early --exclude-module IPython --paths "%CODE%\herramientas\graficar" "%AQUI%graficas.py"
exit /b %errorlevel%

:video
call :entorno video || exit /b 1
call :exe IoH-Video-Gestos video --windowed --collect-submodules winrt --paths "%CODE%\herramientas\video_gestos" "%CODE%\herramientas\video_gestos\app.py"
exit /b %errorlevel%

:entorno
if exist "%IOH_COMPILAR%\%1\listo.txt" exit /b 0
"%PY%" -m venv "%IOH_COMPILAR%\%1" || exit /b 1
"%IOH_COMPILAR%\%1\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary :all: -r "%AQUI%requirements-%1.txt" || exit /b 1
echo listo> "%IOH_COMPILAR%\%1\listo.txt"
exit /b 0

:exe
set "NOMBRE=%~1"
set "VENV=%~2"
set "OPCIONES="
shift
shift
:opciones
if "%~1"=="" goto construir
set OPCIONES=%OPCIONES% %1
shift
goto opciones
:construir
"%IOH_COMPILAR%\%VENV%\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --name %NOMBRE% --distpath "%APPS%" --workpath "%IOH_COMPILAR%\trabajo\%NOMBRE%" --specpath "%IOH_COMPILAR%\trabajo\%NOMBRE%" %OPCIONES%
exit /b %errorlevel%
