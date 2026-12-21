$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
py -3 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'venv falhou' }
$python = '.\.venv\Scripts\python.exe'
& $python -m pip install -r requirements-dev.txt -r requirements-engines.txt
if ($LASTEXITCODE -ne 0) { throw 'dependências falharam' }
& $python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw 'testes falharam' }
& $python -m PyInstaller --noconfirm --clean --onefile --console --name CERBERUS-Studio --icon assets/cerberus.ico --add-data 'assets;assets' --add-data 'ui;ui' --collect-all trimesh --collect-all jsonschema launch_studio.py
if ($LASTEXITCODE -ne 0) { throw 'build falhou' }
Write-Host 'Executável candidato: dist\CERBERUS-Studio.exe. Validar no Windows antes de distribuir.'
