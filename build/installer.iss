; ROcat installer (Inno Setup 6). Built automatically by "Build ROcat.bat".
#define AppName "ROcat"
#define AppVersion "1.0.0"

[Setup]
AppId={{6C0B6F8E-6A3E-4C55-9C1B-0F5C2A7D7A11}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=ROcat
; installs just for you, no admin prompt
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=ROcat-Setup
SetupIconFile=..\assets\ROcat.ico
UninstallDisplayIcon={app}\ROcat.exe
UninstallDisplayName={#AppName}
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"

[Files]
Source: "..\dist\ROcat\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\ROcat.exe"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\ROcat.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ROcat.exe"; Description: "Open ROcat"; Flags: nowait postinstall skipifsilent
; updates from inside ROcat run silently: reopen ROcat when they finish
Filename: "{app}\ROcat.exe"; Flags: nowait; Check: WizardSilent

; Your accounts, looks and settings live in %APPDATA%\ROcat and are kept when
; you uninstall or update, so reinstalling picks up where you left off.
