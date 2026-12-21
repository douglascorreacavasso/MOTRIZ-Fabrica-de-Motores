$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
py -3.11 -m venv .buildvenv
if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar ambiente' }
$p = '.\.buildvenv\Scripts\python.exe'
& $p -m pip install 'pyinstaller==6.12.0' 'scipy==1.17.0' 'cryptography' 'numpy'
if ($LASTEXITCODE -ne 0) { throw 'Falha nas dependências' }
& $p -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Testes falharam' }
& $p -m PyInstaller --clean --noconfirm --console --onefile --name GENESIS --icon assets/genesis.ico --add-data 'assets;assets' --add-data 'studio;studio' studio_server.py
if ($LASTEXITCODE -ne 0) { throw 'Falha no build' }
& $p -m PyInstaller --noconfirm --console --onefile --name GENESIS-Launcher --paths . --icon assets/genesis.ico packaging/launcher.py
if ($LASTEXITCODE -ne 0) { throw 'Falha no launcher' }
$iscc = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
if (!(Test-Path $iscc)) { throw 'Instale Inno Setup 6 para compilar o instalador' }
& $iscc packaging/genesis.iss
if ($LASTEXITCODE -ne 0) { throw 'Falha no instalador' }
Get-FileHash packaging/Output/GENESIS-Setup.exe -Algorithm SHA256
