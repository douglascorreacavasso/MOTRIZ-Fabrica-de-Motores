$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
py -3 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'venv falhou' }
& .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw 'dependências falharam' }
& .\.venv\Scripts\python.exe -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'testes falharam' }
& .\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name CERBERUS --icon assets/cerberus.ico --add-data 'assets;assets' launch.py
if ($LASTEXITCODE -ne 0) { throw 'build falhou' }
Write-Host 'Executável candidato: dist\CERBERUS.exe. Ainda exige validação Windows.'
