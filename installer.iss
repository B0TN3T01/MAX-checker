; MAX Checker — Inno Setup 6

#define AppName      "MAX Checker"
#define AppPublisher "B0TN3T01"
#define AppExeName   "MAX Checker.exe"
#define AppVersion   FileRead(FileOpen("dist\version.txt"))

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName=MAX Checker v{#AppVersion}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://github.com/B0TN3T01/MAX-checker
AppCopyright=B0TN3T01
VersionInfoVersion={#AppVersion}.0
VersionInfoCompany=B0TN3T01
VersionInfoDescription=MAX Checker
VersionInfoProductName=MAX Checker
VersionInfoProductVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\MAX Checker
DefaultGroupName={#AppName}
AllowNoIcons=yes
PrivilegesRequired=lowest
OutputDir=output
OutputBaseFilename=MAX_Checker_Setup_v{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
SetupIconFile=app_icon.ico
UninstallDisplayIcon={app}\{#AppExeName}
UninstallDisplayName=MAX Checker v{#AppVersion}
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startmenuicon"; Description: "Создать ярлык в меню Пуск"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\MAX Checker.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\config.py";       DestDir: "{app}"; Flags: ignoreversion
Source: "dist\version.txt";     DestDir: "{app}"; Flags: ignoreversion
Source: "app_icon.ico";          DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}";          Filename: "{app}\{#AppExeName}"; Tasks: startmenuicon
Name: "{group}\Удалить {#AppName}";  Filename: "{uninstallexe}";      Tasks: startmenuicon
Name: "{commondesktop}\{#AppName}";  Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\__pycache__"
Type: files;          Name: "{app}\settings.json"
Type: files;          Name: "{app}\_proxies_tmp.txt"
