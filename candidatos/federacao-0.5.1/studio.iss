[Setup]
AppId=MOTRIZ.Studio.Fusao.Candidato.051
AppName=MOTRIZ Studio Fusao Candidato
AppVersion=0.5.1
AppVerName=MOTRIZ Studio Fusao 0.5.1-candidato
AppPublisher=Douglas Correa Cavasso
DefaultDirName={localappdata}\Programs\MOTRIZ-Studio-Fusao-Candidato
DefaultGroupName=MOTRIZ Studio Fusao Candidato
PrivilegesRequired=lowest
OutputDir=instalador-studio
OutputBaseFilename=MOTRIZ-Studio-Fusao-Setup-0.5.1-candidato
SetupIconFile=icone-federacao.ico
UninstallDisplayIcon={app}\icone-federacao.ico
Compression=lzma2
SolidCompression=yes
CloseApplications=no
RestartApplications=no
DisableProgramGroupPage=yes
[Files]
Source: "dist\MOTRIZ-Studio-Fusao-0.5.1\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "dist\MOTRIZ-Federacao-0.5.1.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "icone-federacao.ico"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\MOTRIZ Studio Fusao"; Filename: "{app}\MOTRIZ-Studio-Fusao-0.5.1.exe"; IconFilename: "{app}\icone-federacao.ico"
