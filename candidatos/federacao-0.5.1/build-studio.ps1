param([Parameter(Mandatory=$true)][string]$FonteTeste2)
$ErrorActionPreference='Stop'
$staging=$PSScriptRoot
$source=(Resolve-Path -LiteralPath $FonteTeste2).Path
if((Split-Path -Leaf $source) -ne 'motriz-0.5.0-teste-2'){throw 'Use somente a fonte 0.5.0 teste-2 revisada'}
Push-Location $staging
try {
 py -3 -m PyInstaller --noconfirm --console --onefile --name MOTRIZ-Federacao-0.5.1 runtime.py
 if($LASTEXITCODE -ne 0){throw 'Build do runner falhou'}
 # The launcher verifies the runner SHA; compute from the reviewed build, without accepting runtime overrides.
 $runner=(Get-FileHash -LiteralPath "$staging\dist\MOTRIZ-Federacao-0.5.1.exe").Hash.ToLowerInvariant()
 $hostPath="$staging\federation_host.py"
 # Source checkout may produce a different freeze; review and update the literal explicitly.
 if((Get-Content -LiteralPath $hostPath -Raw) -notmatch $runner){throw "Review pinned runner hash before Studio build: $runner"}
 py -3 -m PyInstaller --noconfirm --windowed --disable-windowed-traceback --onedir --name MOTRIZ-Studio-Fusao-0.5.1 --icon "$staging\icone-federacao.ico" --paths $source --collect-submodules motriz --collect-all webview --add-data "$staging\overlay-web;overlay-web" --add-data "$source\motriz\glifos.json;motriz" studio_launcher.py
 if($LASTEXITCODE -ne 0){throw 'Build Studio falhou'}
 Copy-Item -LiteralPath "$staging\dist\MOTRIZ-Federacao-0.5.1.exe" -Destination "$staging\dist\MOTRIZ-Studio-Fusao-0.5.1\MOTRIZ-Federacao-0.5.1.exe"
} finally {Pop-Location}
