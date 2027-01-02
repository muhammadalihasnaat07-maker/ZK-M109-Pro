[Setup]
AppId=ZK-M109-Pro
AppName=ZK-M109 Pro
AppVersion=0.9.19
DefaultDirName={localappdata}\Programs\ZK-M109 Pro
DefaultGroupName=ZK-M109 Pro
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
MinVersion=10.0
OutputDir=..\dist
OutputBaseFilename=ZK-M109-Pro-Setup
SetupIconFile=..\assets\mark.ico
UninstallDisplayIcon={app}\ZK-M109-Pro.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes

[Tasks]
Name: "desktop"; Description: "Create a desktop shortcut"; Flags: unchecked
Name: "startup"; Description: "Launch at Windows sign-in"; Flags: unchecked

[Files]
Source: "..\dist\ZK-M109-Pro\*"; DestDir: "{app}"; Excludes: "portable.flag,data\*"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\ZK-M109 Pro"; Filename: "{app}\ZK-M109-Pro.exe"
Name: "{autodesktop}\ZK-M109 Pro"; Filename: "{app}\ZK-M109-Pro.exe"; Tasks: desktop

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "ZK-M109 Pro"; ValueData: """{app}\ZK-M109-Pro.exe"" --tray"; Tasks: startup

[Run]
Filename: "{app}\ZK-M109-Pro.exe"; Description: "Launch ZK-M109 Pro"; Flags: postinstall nowait skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Saved: String;
begin
  if CurUninstallStep = usUninstall then
    if RegQueryStringValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'ZK-M109 Pro', Saved) then
      if Pos(ExpandConstant('{app}\ZK-M109-Pro.exe'), Saved) > 0 then
        RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'ZK-M109 Pro');
end;
