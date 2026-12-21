; Receita Inno Setup 6. Executar após build.ps1; ainda não compilada/testada.
[Setup]
AppId={{3E02AF92-6464-4BB4-A06F-312C91999DB1}
AppName=CERBERUS
AppVersion=0.6.0
DefaultDirName={localappdata}\Programs\CERBERUS
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=CERBERUS-Studio-Setup
SetupIconFile=..\assets\cerberus.ico
UninstallDisplayIcon={app}\CERBERUS-Studio.exe
Compression=lzma2
SolidCompression=yes
[Files]
Source: "..\dist\CERBERUS-Studio.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{autoprograms}\CERBERUS"; Filename: "{app}\CERBERUS-Studio.exe"
[Run]
Filename: "{app}\CERBERUS-Studio.exe"; Description: "Abrir CERBERUS"; Flags: nowait postinstall skipifsilent
