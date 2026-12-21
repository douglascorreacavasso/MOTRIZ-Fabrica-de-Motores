# Run on Windows x64 in an isolated Python environment. Build candidate, not certified.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
python -m pip install -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'Falha nas dependencias' }
python -m PyInstaller --noconfirm --clean --onedir --name IRIS-Studio --icon assets/iris.ico --add-data 'assets;assets' --add-data 'studio;studio' --add-data 'evidencias/entrada_sintetica.png;evidencias' --add-data 'evidencias/fluxograma.png;evidencias' scripts/entry_studio.py
if ($LASTEXITCODE -ne 0) { throw 'Falha na compilacao' }
Write-Host 'Candidato portatil gerado. Testar em Windows limpo antes de instalar/distribuir.'
