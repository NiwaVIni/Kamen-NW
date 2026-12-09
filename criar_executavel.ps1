$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$dest = Join-Path $env:USERPROFILE "AssistenteVoz"
$venvPy = Join-Path $dest "venv\Scripts\python.exe"

Write-Host "== Criar executavel do assistente de voz ==" -ForegroundColor Cyan

if (-not (Test-Path $venvPy)) {
    Write-Host "A instalacao ainda nao foi feita. Rode instalar.bat primeiro." -ForegroundColor Yellow
    exit
}

# Usa sempre a versao mais recente do assistente.py que estiver ao lado deste script
$fonte = Join-Path $here "assistente.py"
if (Test-Path $fonte) { Copy-Item $fonte $dest -Force }

Set-Location $dest
Write-Host "Instalando o PyInstaller..."
& $venvPy -m pip install --upgrade pyinstaller
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar o PyInstaller." }

Write-Host "Gerando o executavel (pode levar de 5 a 15 minutos)..."
& $venvPy -m PyInstaller --noconfirm --onedir --noconsole --name AssistenteVoz `
    --collect-all faster_whisper --collect-all ctranslate2 --collect-all av `
    --collect-all onnxruntime --collect-all sounddevice `
    --collect-all edge_tts --collect-all certifi `
    --hidden-import pystray._win32 assistente.py
if ($LASTEXITCODE -ne 0) { throw "Falha ao gerar o executavel." }

$exe = Join-Path $dest "dist\AssistenteVoz\AssistenteVoz.exe"
if (-not (Test-Path $exe)) { throw "O arquivo AssistenteVoz.exe nao foi encontrado." }

# Atalho na Area de Trabalho
$desktop = [Environment]::GetFolderPath("Desktop")
$lnk = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $desktop "Assistente de voz.lnk"))
$lnk.TargetPath = $exe
$lnk.WorkingDirectory = Split-Path $exe
$lnk.Save()

Write-Host ""
Write-Host "Pronto!" -ForegroundColor Green
Write-Host "Executavel: $exe"
Write-Host "Atalho criado na Area de Trabalho: Assistente de voz"
Write-Host "Erros e mensagens ficam em: $dest\assistente.log"
