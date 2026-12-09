@echo off
cd /d "%~dp0"
rem Recorta o trecho de video da abertura. Ex.: preparar-abertura.bat --inicio 36.9 --fim 41.6
venv\Scripts\python.exe preparar_abertura.py %*
pause
