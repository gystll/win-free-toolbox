#define MyAppName "Windows 免费百宝箱（防坑版）"
#define MyAppVersion "1.0.0"
#define MyAppExeName "Windows免费百宝箱(防坑版).exe"

[Setup]
AppId={{8E310CE9-C926-4636-BDF8-F7C735B479B8}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Windows 免费百宝箱（纯本地离线版）
DefaultDirName={autopf}\WinFreeToolbox
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=dist
OutputBaseFilename=Windows免费百宝箱(防坑版)_安装包
SetupIconFile=assets\app.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式（推荐）"; GroupDescription: "附加选项:"; Flags: checkedonce

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "立即打开 {#MyAppName}"; Flags: nowait postinstall skipifsilent
