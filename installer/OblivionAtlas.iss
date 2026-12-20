#ifndef AppVersion
  #error AppVersion must be supplied from the repository VERSION file.
#endif

#define AppName "Oblivion Atlas"
#define StageDir "..\dist\stage\Oblivion Atlas"

[Setup]
AppId=SmashAtoms.OblivionAtlas
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=SmashAtoms
AppPublisherURL=https://github.com/SmashAtoms/Oblivion-Tracker
AppUpdatesURL=https://github.com/SmashAtoms/Oblivion-Tracker/releases/latest
AppSupportURL=https://github.com/SmashAtoms/Oblivion-Tracker/issues
DefaultDirName={userpf}\Oblivion Atlas
DefaultGroupName=Oblivion Atlas
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\dist
OutputBaseFilename=Oblivion-Atlas-v{#AppVersion}-Windows-x64-Setup
SetupIconFile=..\desktop\OblivionAtlas.Desktop\Assets\OblivionAtlas.ico
UninstallDisplayIcon={app}\OblivionAtlas.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
UsePreviousAppDir=yes
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "{#StageDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\.local\MicrosoftEdgeWebview2Setup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall; Check: NeedsWebView2

[InstallDelete]
Type: filesandordirs; Name: "{app}\App\frontend\dist"

[Icons]
Name: "{group}\Oblivion Atlas"; Filename: "{app}\OblivionAtlas.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Oblivion Atlas"; Filename: "{app}\OblivionAtlas.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{tmp}\MicrosoftEdgeWebview2Setup.exe"; Parameters: "/silent /install"; StatusMsg: "Installing Microsoft Edge WebView2 Runtime…"; Flags: runhidden waituntilterminated; Check: NeedsWebView2
Filename: "{app}\OblivionAtlas.exe"; Description: "Open Oblivion Atlas"; Flags: nowait postinstall skipifsilent; Check: WebView2Ready

[Code]
function RuntimeVersionPresent(RootKey: Integer; KeyName: String): Boolean;
var
  Value: String;
begin
  Result := RegQueryStringValue(RootKey, KeyName, 'pv', Value) and
    (Value <> '') and (Value <> '0.0.0.0');
end;

function NeedsWebView2(): Boolean;
begin
  Result := not RuntimeVersionPresent(HKCU,
    'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}') and
    not RuntimeVersionPresent(HKLM32,
    'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}');
end;

function WebView2Ready(): Boolean;
begin
  Result := not NeedsWebView2();
end;

// User data is always outside {app}. The uninstaller deliberately leaves
// %LOCALAPPDATA%\OblivionAtlas untouched.
