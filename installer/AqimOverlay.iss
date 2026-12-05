; Inno Setup 6 Script for Aqim Overlay (أَقِمْ)
; Builds a single-click Windows installer (no Python or admin rights required)

#ifndef AppVersion
  #define AppVersion "2.0.0"
#endif

#define AppName "Aqim Overlay"
#define AppDisplayName "أَقِمْ — Aqim Overlay"
#define AppPublisher "Nawwaf (immortal) | Discord: pci9"
#define AppURL "https://github.com/IMMortal-8/aqim_overlay"
#define AppExeName "AqimOverlay.exe"

[Setup]
AppId={{8D7E4A62-6F9C-4E12-A9F5-3C2B84A0C7E1}
AppName={#AppDisplayName}
AppVersion={#AppVersion}
AppVerName={#AppDisplayName} {#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}/issues
AppUpdatesURL={#AppURL}/releases
DefaultDirName={localappdata}\Programs\AqimOverlay
DefaultGroupName={#AppDisplayName}
DisableProgramGroupPage=yes
LicenseFile=..\LICENSE
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\dist\installer
OutputBaseFilename=AqimOverlay_Setup_{#AppVersion}
SetupIconFile=..\assets\aqim.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut (إنشاء اختصار على سطح المكتب)"; GroupDescription: "Additional shortcuts:"; Flags: checkedonce
Name: "startup"; Description: "Launch Aqim Overlay automatically when Windows starts (التشغيل التلقائي مع ويندوز)"; GroupDescription: "Startup:"; Flags: unchecked

[Files]
Source: "..\dist\AqimOverlay\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppDisplayName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\أَقِمْ - Aqim Overlay"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "AqimOverlay"; ValueData: """{app}\{#AppExeName}"""; Flags: uninsdeletevalue; Tasks: startup

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Launch {#AppDisplayName} now (تشغيل التطبيق الآن)"; Flags: nowait postinstall skipifsilent
