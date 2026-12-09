@echo off
cd /d "%~dp0"
echo Atualizando a voz natural (edge-tts)...
venv\Scripts\python.exe -m pip install -U edge-tts
echo.
echo Pronto. Agora rode testar-voz.bat de novo.
pause
