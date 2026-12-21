#define AppName "HEUREKA"
#define AppVersion "1.0.0"
[Setup]
AppId={{3E6F436B-764B-46DA-8071-37BD49D6EE27}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Douglas Corrêa Cavasso
DefaultDirName={localappdata}\Programs\HEUREKA
DefaultGroupName=HEUREKA
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\setup
OutputBaseFilename=Instalar_Windows
SetupIconFile=..\heureka\ui\assets\icone.ico
UninstallDisplayIcon={app}\HEUREKA.exe
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
DisableProgramGroupPage=yes
WizardStyle=modern
[Files]
Source: "..\dist\HEUREKA\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\HEUREKA"; Filename: "{app}\HEUREKA.exe"
Name: "{autodesktop}\HEUREKA"; Filename: "{app}\HEUREKA.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Criar atalho na área de trabalho"; Flags: unchecked
[Run]
Filename: "{app}\HEUREKA.exe"; Description: "Abrir HEUREKA"; Flags: nowait postinstall skipifsilent
