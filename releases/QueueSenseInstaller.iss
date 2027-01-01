[Setup]
AppId={{8D4F6A2E-1B3C-4E91-9A2D-5F1A7B8C9D0E}
AppName=QueueSense Studio
AppVersion=1.4.1
AppPublisher=QueueSense Project (KLH Batch 08)
AppPublisherURL=https://github.com/HarshithVarma-28/QueueSense
AppSupportURL=https://github.com/HarshithVarma-28/QueueSense/issues
DefaultDirName={localappdata}\Programs\QueueSense
DefaultGroupName=QueueSense Studio
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\releases
OutputBaseFilename=QueueSense-Windows-x64-Installer
SetupIconFile=..\desktop\queuesense.ico
UninstallDisplayIcon={app}\QueueSense.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\releases\QueueSense_dir\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\QueueSense Studio"; Filename: "{app}\QueueSense.exe"; IconFilename: "{app}\queuesense.ico"
Name: "{autodesktop}\QueueSense Studio"; Filename: "{app}\QueueSense.exe"; IconFilename: "{app}\queuesense.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\QueueSense.exe"; Description: "{cm:LaunchProgram,QueueSense Studio}"; Flags: nowait postinstall skipifsilent
