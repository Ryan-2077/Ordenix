@echo off
setlocal
pushd "%~dp0" || exit /b 1
py -3.15 -c "import sys" >nul 2>&1
if errorlevel 1 goto alternativa
py -3.15 iniciar315.py abrir
goto resultado
:alternativa
python iniciar315.py abrir
:resultado
if errorlevel 1 goto fallo
popd
rem Listo
exit /b 0
:fallo
echo Revisa el mensaje anterior. Conserva la captura si necesitas asistencia.
popd
pause
exit /b 1
