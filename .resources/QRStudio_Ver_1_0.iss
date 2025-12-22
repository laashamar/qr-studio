AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
LicenseFile=C:\Users\laash\QR_Studio\.resources\LICENSE.txt
; Viser sikkerhetsinformasjonen i selve installasjonsveiviseren
InfoBeforeFile=C:\Users\laash\QR_Studio\.resources\security_info.rtf
OutputDir=C:\Users\laash\QR_Studio\.installers
OutputBaseFilename=QRStudio_Setup_v1.0
SetupIconFile=C:\Users\laash\QR_Studio\.resources\QR-Studio256_transparent.ico
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "norwegian"; MessagesFile: "compiler:Languages\Norwegian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; 1. Hovedfilen (denne ligger i rotmappen til appen)
Source: "C:\Users\laash\QR_Studio\dist\QR-Studio\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

; 2. AVHENGIGHETER (Må ligge i \_internal for at python312.dll skal bli funnet)
Source: "C:\Users\laash\QR_Studio\dist\QR-Studio\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs

; 3. RESSURSER (Viktig for ikoner og HTML-verktøytips i appen din)
Source: "C:\Users\laash\QR_Studio\.resources\*"; DestDir: "{app}\.resources"; Flags: ignoreversion recursesubdirs createallsubdirs

; 4. SIKKERHETSINFO (Lagres som en fil i installasjonsmappen)
Source: "C:\Users\laash\QR_Studio\.resources\security_info.rtf"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
