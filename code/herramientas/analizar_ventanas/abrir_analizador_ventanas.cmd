@echo off
setlocal
python "%~dp0analizar_ventanas.py" %*
if errorlevel 1 pause
