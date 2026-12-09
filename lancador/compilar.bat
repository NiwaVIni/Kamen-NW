@echo off
rem Gera "Kamen NW.exe" (lancador sem console) na pasta do assistente, com icone proprio.
cd /d "%~dp0"
"%~dp0..\venv\Scripts\python.exe" gerar_icone.py
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe -nologo -target:winexe -codepage:65001 -win32icon:KamenNW.ico "-out:..\Kamen NW.exe" KamenNW.cs
echo Pronto: "%~dp0..\Kamen NW.exe"
pause
