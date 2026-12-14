[Setup]
CloseApplications=yes
RestartApplications=yes
AppId={{8E4A9B21-4C3D-4F1A-9B7E-2D6F8A1C3E50}
AppName=Scanpro YouTube Downloader & Auto-Upscaler
AppVersion=1.0.2
AppPublisher=Moh. Aan Khunaifi
AppCopyright=Copyright (C) 2026 Moh. Aan Khunaifi
DefaultDirName={autopf}\ScanproYT
DefaultGroupName=Scanpro YT Downloader
AllowNoIcons=yes
OutputDir=installer_output
OutputBaseFilename=ScanproYT_Setup_v1.0.2
SetupIconFile=assets\app_icon.ico
UninstallDisplayIcon={app}\ScanproYT.exe
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\ScanproYT\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Scanpro YT Downloader"; Filename: "{app}\ScanproYT.exe"
Name: "{group}\Uninstall Scanpro YT Downloader"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Scanpro YT Downloader"; Filename: "{app}\ScanproYT.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\ScanproYT.exe"; Description: "{cm:LaunchProgram,Scanpro YT Downloader}"; Flags: nowait postinstall skipifsilent