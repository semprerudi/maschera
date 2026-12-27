; MASCHERA — Inno-Setup-Rezept fuer den Windows-Installer.
;
; Nicht von Hand aufrufen: `tools/paket/windows_bauen.py` setzt die zwei
; Werte und ruft ISCC. `Fassung` kommt aus `app/serve.py` — die einzige
; Quelle —, `Quelle` ist das Verzeichnis, das PyInstaller gebaut hat.
;
; Installiert ohne Zutun OHNE Administratorrechte in den Benutzerordner. Ein
; Werkzeug, das nichts ausser den eigenen Einstellungen schreibt, braucht
; keine Rechte am ganzen Rechner.

#ifndef Fassung
  #error "Fassung fehlt — ueber windows_bauen.py bauen"
#endif
#ifndef Quelle
  #error "Quelle fehlt — ueber windows_bauen.py bauen"
#endif

; Das Testpaket mit Grafikkarte (`windows_bauen.py --grafikkarte`) steht neben
; einem normalen MASCHERA: eigener Name, eigener Ordner, eigene Kennung.
#ifdef Grafikkarte
  #define Name "MASCHERA Grafikkarte-Test"
  #define Datei "x64-grafikkarte-test-setup"
#else
  #define Name "MASCHERA"
  #define Datei "x64-setup"
#endif

[Setup]
; Die Kennung bleibt ueber alle Fassungen gleich — daran erkennt Windows
; ein Update statt einer zweiten Installation.
#ifdef Grafikkarte
AppId={{B30A6F0E-3C1D-4E1B-9C57-7F0E5D2A4C68}
#else
AppId={{525570EC-5046-4E6B-B22F-10BCDF2732AE}
#endif
AppName={#Name}
AppVersion={#Fassung}
AppVerName={#Name} {#Fassung}
AppPublisher=MASCHERA
AppPublisherURL=https://www.maschera.ch
AppSupportURL=https://github.com/semprerudi/maschera/issues
DefaultDirName={autopf}\{#Name}
DefaultGroupName={#Name}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
; Fuer Organisationen (seit 3.1.0): `setup.exe /ALLUSERS /VERYSILENT` aus einer
; erhoehten Sitzung (Intune, SCCM, Gruppenrichtlinie) installiert fuer den ganzen
; Rechner. Nur ueber die Befehlszeile: im Dialog bliebe die Frage fuer alle
; anderen eine Huerde.
PrivilegesRequiredOverridesAllowed=commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=MASCHERA-{#Fassung}-{#Datei}
SetupIconFile=..\..\app\static\favicon.ico
UninstallDisplayIcon={app}\MASCHERA.exe
; Das Modell (1,2 GB) laesst sich kaum komprimieren — Gewichte sind fast
; Zufallszahlen. Es liegt deshalb unkomprimiert im Installer; alles andere
; komprimiert, aber nicht als ein einziger Block, sonst muss beim
; Installieren alles am Stueck entpackt werden.
Compression=lzma2
SolidCompression=no
WizardStyle=modern
; Die Sprache nach der Region, nicht nach der Oberflaechensprache: eine
; englische Oberflaeche mit Region Schweiz waehlte sonst Italienisch.
; Gemessen an einem Probe-Installer: mit `locale` kommt Deutsch.
LanguageDetectionMethod=locale
; Signiert nur im Release (seit 3.0.0, S10): `windows_bauen.py --signieren`
; setzt `Signieren` und uebergibt das Werkzeug `maschera` (signtool mit dem
; Certum-Zertifikat). Inno signiert damit Installer UND Deinstallierer.
#ifdef Signieren
SignTool=maschera
SignedUninstaller=yes
#endif

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Das Modell ungepackt (nocompression): ONNX laesst sich kaum verdichten. Seit 3.0.0
; liegt es unter onnx\, wo windows_bauen.py es ablegt (vorher runs\, Probelauf 3.0.0).
Source: "{#Quelle}\*"; DestDir: "{app}"; Excludes: "\_internal\maschera\onnx\*"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#Quelle}\_internal\maschera\onnx\*"; DestDir: "{app}\_internal\maschera\onnx"; Flags: ignoreversion recursesubdirs createallsubdirs nocompression
; Die Lizenztexte — das gebaute Paket steht unter AGPL-3.0.
Source: "..\..\LICENSE"; DestDir: "{app}\lizenzen"; Flags: ignoreversion
Source: "..\..\LICENSE-AGPL-3.0.txt"; DestDir: "{app}\lizenzen"; Flags: ignoreversion
Source: "..\..\LIZENZ.md"; DestDir: "{app}\lizenzen"; Flags: ignoreversion
; Die Lizenzen der Bibliotheken, erzeugt von windows_bauen.py (seit 2.8.0).
Source: "..\..\dist\windows-bau\lizenzen-dritter.txt"; DestDir: "{app}\lizenzen"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#Name}"; Filename: "{app}\MASCHERA.exe"
Name: "{autodesktop}\{#Name}"; Filename: "{app}\MASCHERA.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MASCHERA.exe"; Description: "{cm:LaunchProgram,{#Name}}"; Flags: nowait postinstall skipifsilent

[Code]
// ⚠️ Bei hoher Skalierung (gemessen bei 250 %) schneidet Inno Setup das
// Kaestchen in beiden Listen links ab — Aufgaben und Schlussseite, im
// modernen wie im klassischen Stil. Rechts vom Text laesst es sich nicht
// setzen; eingerueckt ist es ganz sichtbar. Am Probe-Installer geprueft.
procedure InitializeWizard;
begin
  WizardForm.TasksList.Offset := WizardForm.TasksList.Offset + ScaleX(6);
  WizardForm.RunList.Offset := WizardForm.RunList.Offset + ScaleX(6);
end;
