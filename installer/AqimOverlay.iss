; Inno Setup 6 Script for Aqim Overlay (أَقِمْ)
; Bilingual (Arabic + English) single-click Windows installer — no Python required

#ifndef AppVersion
  #define AppVersion "2.4.1"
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
OutputBaseFilename=AqimOverlay_Setup
SetupIconFile=..\aqim_overlay\assets\aqim.ico
UninstallDisplayIcon={app}\{#AppExeName}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
RestartApplications=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
WelcomeLabel1=أهلاً بك في تثبيت {#AppDisplayName}%nWelcome to the {#AppName} Setup Wizard
WelcomeLabel2=سيقوم هذا المثبّت بتثبيت تطبيق أَقِمْ (مفتوح المصدر — بدون الحاجة لبايثون) على جهازك.%n%nThis will install {#AppName} {#AppVersion} (100%% Open Source, no Python required) on your computer.%n%nDeveloper / المطور: Nawwaf (immortal) — Discord: pci9
WizardLicense=اتفاقية الترخيص — License Agreement (MIT Open Source)
LicenseLabel=يرجى قراءة رخصة المصدر المفتوح (عربي + English) قبل المتابعة:%nPlease read the following Open Source MIT License before continuing:
LicenseAccepted=أوافق على الاتفاقية — I &accept the agreement
LicenseNotAccepted=لا أوافق — I &do not accept the agreement
FinishedHeadingLabel=تم التثبيت بنجاح! — Setup Completed
FinishedLabel=تم تثبيت {#AppDisplayName} بنجاح على جهازك. يمكنك تشغيله الآن والبدء فوراً.%n%n{#AppName} has been installed on your computer and is ready to use.

[Tasks]
Name: "desktopicon"; Description: "إنشاء اختصار على سطح المكتب — Create a desktop shortcut"; GroupDescription: "خيارات إضافية — Additional shortcuts:"; Flags: checkedonce
Name: "startup"; Description: "التشغيل التلقائي مع ويندوز — Launch automatically when Windows starts"; GroupDescription: "بدء التشغيل — Startup:"; Flags: unchecked

[Files]
Source: "..\dist\AqimOverlay\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppDisplayName}"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\أَقِمْ - Aqim Overlay"; Filename: "{app}\{#AppExeName}"; IconFilename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "AqimOverlay"; ValueData: """{app}\{#AppExeName}"""; Flags: uninsdeletevalue; Tasks: startup

[UninstallDelete]
Type: filesandordirs; Name: "{app}"

[Run]
Filename: "{app}\{#AppExeName}"; Description: "تشغيل {#AppDisplayName} الآن — Launch {#AppName} now"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#AppExeName}"; Flags: nowait postinstall skipifnotsilent

[Code]
procedure StopRunningAqim();
var
  ResultCode: Integer;
begin
  { Stop AqimOverlay and its QtWebEngineProcess WITHOUT /T so an installer spawned by the app never kills itself }
  Exec('taskkill.exe', '/F /IM AqimOverlay.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Exec('taskkill.exe', '/F /IM QtWebEngineProcess.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Sleep(600);
end;

function InitializeSetup(): Boolean;
begin
  StopRunningAqim();
  Result := True;
end;

function InitializeUninstall(): Boolean;
begin
  StopRunningAqim();
  Result := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    { Also remove startup registry entry if it was enabled from inside the app }
    RegDeleteValue(HKEY_CURRENT_USER, 'Software\Microsoft\Windows\CurrentVersion\Run', 'AqimOverlay');
  end;
end;
