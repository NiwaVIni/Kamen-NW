@echo off
cd /d "%~dp0"
venv\Scripts\python.exe preparar_henshins.py %*
pause
