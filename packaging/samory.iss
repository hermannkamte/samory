; Inno Setup — installation par utilisateur, sans droits administrateur. Compilé par la CI (windows-latest).
#define V "4.0.1-rc.7"
[Setup]
AppId={{6D1A7C2E-5E0B-4F5B-9C8A-5A4D0E5A8B11}
AppName=SAMORY
AppVersion={#V}
AppPublisher=Hermann Kamté
DefaultDirName={localappdata}\Programs\Samory
DefaultGroupName=SAMORY
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\release
OutputBaseFilename=SAMORY-Setup-x64
SetupIconFile=..\assets\samory.ico
UninstallDisplayIcon={app}\Samory.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: checkedonce
[Files]
Source: "..\dist\Samory\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion
Source: "..\extension\dist\chromium\*"; DestDir: "{app}\extension\chromium"; Flags: recursesubdirs ignoreversion
Source: "..\extension\dist\firefox\*"; DestDir: "{app}\extension\firefox"; Flags: recursesubdirs ignoreversion
[Icons]
Name: "{autoprograms}\SAMORY"; Filename: "{app}\Samory.exe"
Name: "{autodesktop}\SAMORY"; Filename: "{app}\Samory.exe"; Tasks: desktopicon
[Run]
Filename: "{app}\Samory.exe"; Parameters: "install-host"; Flags: runhidden; StatusMsg: "Connexion aux navigateurs…"
Filename: "{app}\Samory.exe"; Description: "{cm:LaunchProgram,SAMORY}"; Flags: nowait postinstall skipifsilent
[UninstallRun]
Filename: "{app}\Samory.exe"; Parameters: "uninstall-host"; Flags: runhidden; RunOnceId: "UnregHost"
; Les téléchargements et préférences (%LOCALAPPDATA%\Samory) ne sont PAS supprimés.
