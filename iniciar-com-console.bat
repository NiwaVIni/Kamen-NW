@echo off
cd /d "%~dp0"
venv\Scripts\python.exe -X faulthandler assistente.py
echo.
echo O assistente fechou (codigo %ERRORLEVEL%). Se nao foi voce, veja falhas.log nesta pasta.
pause
