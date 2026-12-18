; Inno Setup — installation par utilisateur (pas d'élévation). Non compilé ni testé sous Windows dans cette livraison.
[Setup]
AppName=Samory
AppVersion=4.0.0
DefaultDirName={localappdata}\Programs\Samory
PrivilegesRequired=lowest
OutputBaseFilename=Samory-4.0.0-setup
UninstallDisplayName=Samory
[Files]
Source: "..\dist\Samory.exe"; DestDir: "{app}"
[Icons]
Name: "{autoprograms}\Samory"; Filename: "{app}\Samory.exe"
[Run]
Filename: "{app}\Samory.exe"; Parameters: "install-host"; Flags: runhidden
[UninstallRun]
Filename: "{app}\Samory.exe"; Parameters: "install-host --uninstall"; Flags: runhidden
; Les téléchargements et préférences (%LOCALAPPDATA%\Samory) ne sont PAS supprimés à la désinstallation.
