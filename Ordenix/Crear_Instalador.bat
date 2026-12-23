@echo off
setlocal
pushd "%~dp0" || exit /b 1
echo Ordenix 1.4.0 - Generar instalador de Windows
py -3.15 -c "import sys" >nul 2>&1
if errorlevel 1 goto alternativa
py -3.15 iniciar315.py setup
goto resultado
:alternativa
python iniciar315.py setup
:resultado
if errorlevel 1 goto fallo
popd
pause
exit /b 0
:fallo
echo Revisa el mensaje anterior. Revisa la ruta del registro indicada en pantalla.
popd
pause
exit /b 1
