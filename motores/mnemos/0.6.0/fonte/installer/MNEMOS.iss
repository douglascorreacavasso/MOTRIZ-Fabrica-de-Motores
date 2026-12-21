[Setup]
AppId=MNEMOS-Local-Studio
AppName=MNEMOS Studio
AppVersion=0.6.0
DefaultDirName={localappdata}\Programs\MNEMOS
DefaultGroupName=MNEMOS
PrivilegesRequired=lowest
OutputDir=..\release
OutputBaseFilename=MNEMOS-Setup-0.6.0
SetupIconFile=..\assets\mnemos.ico
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
UninstallDisplayIcon={app}\MNEMOS.exe
[Files]
Source: "..\dist\MNEMOS\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{group}\MNEMOS Studio"; Filename: "{app}\MNEMOS.exe"
Name: "{userdesktop}\MNEMOS Studio"; Filename: "{app}\MNEMOS.exe"
[Run]
Filename: "{app}\MNEMOS.exe"; Description: "Abrir MNEMOS Studio"; Flags: nowait postinstall skipifsilent
