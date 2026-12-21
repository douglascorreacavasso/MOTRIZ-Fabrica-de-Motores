# Execute no Windows, em ambiente virtual isolado. Gera EXE portátil, não instalador.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
python -m pip install -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'Falha nas dependencias' }
python -m PyInstaller --noconfirm --clean --windowed --onedir --name IRIS --icon assets/iris.ico --add-data 'assets;assets' scripts/entry.py
if ($LASTEXITCODE -ne 0) { throw 'Falha na compilacao' }
