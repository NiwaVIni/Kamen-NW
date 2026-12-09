$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$dest = Join-Path $env:USERPROFILE "AssistenteVoz"
$modelo = "qwen2.5:3b"

Write-Host "== Assistente de voz: instalacao ==" -ForegroundColor Cyan

# 1. Python 3.10 a 3.12
$ok = $false
try {
    $ver = (& python --version 2>&1) | Out-String
    if ($ver -match "Python 3\.(10|11|12)") { $ok = $true }
} catch {}
if (-not $ok) {
    Write-Host "Python 3.10-3.12 nao encontrado. Instalando o Python 3.12 pelo winget..."
    winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
    Write-Host ""
    Write-Host "Feche esta janela e de dois cliques em instalar.bat de novo para continuar." -ForegroundColor Yellow
    exit
}
Write-Host "Python ok: $ver"

# 2. Copiar arquivos
New-Item -ItemType Directory -Force -Path $dest | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $dest "sons\henshin") | Out-Null
if ((Resolve-Path $here).Path -ne (Resolve-Path $dest).Path) {
    Get-ChildItem $here -File | Where-Object { $_.Extension -in ".py", ".bat", ".txt", ".ps1", ".md" } |
        ForEach-Object { Copy-Item $_.FullName $dest -Force }
    # sons: copia so o que ainda nao existe (nunca apaga nem troca os sons que voce ja colocou)
    $sonsOrigem = Join-Path $here "sons"
    if (Test-Path $sonsOrigem) {
        Get-ChildItem $sonsOrigem -Recurse -File | ForEach-Object {
            $rel = $_.FullName.Substring($sonsOrigem.Length).TrimStart("\")
            $alvo = Join-Path (Join-Path $dest "sons") $rel
            if (-not (Test-Path $alvo)) {
                New-Item -ItemType Directory -Force -Path (Split-Path $alvo) | Out-Null
                Copy-Item $_.FullName $alvo
            }
        }
    }
}

# 3. Ambiente virtual e dependencias
Write-Host "Instalando dependencias (pode demorar alguns minutos)..."
& python -m venv (Join-Path $dest "venv")
$venvPy = Join-Path $dest "venv\Scripts\python.exe"
& $venvPy -m pip install --upgrade pip
& $venvPy -m pip install -r (Join-Path $dest "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar as dependencias." }

# 4. Ollama + modelo
$ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
if (-not (Test-Path $ollama)) {
    $cmd = Get-Command ollama -ErrorAction SilentlyContinue
    if ($cmd) { $ollama = $cmd.Source }
}
if (-not (Test-Path $ollama)) {
    Write-Host "Instalando o Ollama pelo winget..."
    winget install -e --id Ollama.Ollama --accept-source-agreements --accept-package-agreements
    $ollama = Join-Path $env:LOCALAPPDATA "Programs\Ollama\ollama.exe"
}
if (Test-Path $ollama) {
    Write-Host "Baixando o modelo $modelo (cerca de 2 GB)..."
    & $ollama pull $modelo
    if ($LASTEXITCODE -ne 0) {
        Start-Process -WindowStyle Hidden $ollama "serve"
        Start-Sleep -Seconds 6
        & $ollama pull $modelo
    }
} else {
    Write-Host "Nao consegui localizar o Ollama. Instale em ollama.com e rode: ollama pull $modelo" -ForegroundColor Yellow
}

# 5. Atalhos de inicio
if (-not (Test-Path (Join-Path $dest "iniciar.bat"))) {
    Set-Content -Path (Join-Path $dest "iniciar.bat") -Encoding ASCII -Value "@echo off`r`ncd /d `"%~dp0`"`r`nstart `"`" venv\Scripts\pythonw.exe assistente.py"
}

$resp = Read-Host "Iniciar o assistente junto com o Windows? (s/n)"
if ($resp -eq "s") {
    $startup = [Environment]::GetFolderPath("Startup")
    $lnk = (New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $startup "AssistenteVoz.lnk"))
    $lnk.TargetPath = Join-Path $dest "iniciar.bat"
    $lnk.WorkingDirectory = $dest
    $lnk.WindowStyle = 7
    $lnk.Save()
    Write-Host "Atalho de inicializacao criado."
}

Write-Host ""
Write-Host "Pronto! Pasta: $dest" -ForegroundColor Green
Write-Host "Na primeira vez, use iniciar-com-console.bat (baixa os modelos de voz e mostra erros)."
Write-Host "Depois, use iniciar.bat para rodar em segundo plano."
