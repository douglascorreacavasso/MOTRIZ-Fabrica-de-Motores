[Setup]
AppId={{9B7A613C-05E1-4D62-9230-45B04F1A5068}
AppName=GENESIS - Motor de Evolucao Criativa
AppVersion=0.7.0
DefaultDirName={localappdata}\Programs\GENESIS
DefaultGroupName=GENESIS
PrivilegesRequired=lowest
OutputBaseFilename=GENESIS-Setup
SetupIconFile=..\assets\genesis.ico
UninstallDisplayIcon={app}\GENESIS-Launcher.exe
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
[Files]
Source: "..\dist\GENESIS.exe"; DestDir: "{app}\versions\0.7.0"; Flags: ignoreversion onlyifdoesntexist
Source: "..\dist\GENESIS-Launcher.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\GENESIS"; Filename: "{app}\GENESIS-Launcher.exe"
Name: "{group}\GENESIS - Restaurar versão"; Filename: "{app}\GENESIS-Launcher.exe"; Parameters: "--rollback"
[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var P: String;
begin
  if CurStep = ssPostInstall then begin
    P := ExpandConstant('{app}\active.json');
    if not FileExists(P) then
      SaveStringToFile(P, '{"active":"0.7.0","previous":null}', False);
  end;
end;
[Run]
Filename: "{app}\GENESIS-Launcher.exe"; Description: "Iniciar GENESIS"; Flags: nowait postinstall skipifsilent
