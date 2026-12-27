# Certum SimplySign auf einem Windows-Laeufer anmelden (seit 3.0.0, S10).
#
#     pwsh tools/paket/certum_anmelden.ps1
#
# Liest CERTUM_EMAIL und CERTUM_OTPAUTH (die ganze Zeile `otpauth://totp/...`
# aus dem QR-Code der SimplySign-Aktivierung) aus der Umgebung. Beide stehen
# nur in der GitHub-Umgebung `signatur` und gelten zusammen wie ein
# privater Schluessel: wer sie hat, signiert als MASCHERA, bis der QR-Code
# bei Certum neu ausgestellt wird. Eingetragen werden sie vom Anwender.
#
# Ablauf:
#   1. SimplySign Desktop holen, gegen Pruefsumme UND Signatur von
#      Asseco/Certum pruefen, still installieren.
#   2. Einen Code nach RFC 6238 aus dem Geheimnis rechnen (Verfahren,
#      Stellen und Takt aus der otpauth-Zeile) und mit `/autologin`
#      anmelden. Ein Code gilt einmal: neue Versuche nur im naechsten Takt.
#   3. Warten, bis das Zertifikat im Speicher des Benutzers steht, und
#      Fingerabdruck und signtool fuer die naechsten Schritte ablegen.
#
# Kein fremdes Action-Paket: der Ablauf folgt dem, was andere Projekte
# offengelegt haben (TIANLI0/codesign, jay0lee/certum-cloud-code-sign), ist
# aber hier selbst geschrieben, damit nichts Fremdes das Geheimnis sieht.
# Nichts davon gibt das Geheimnis oder einen Code aus.

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Fassung = '9.4.3.90'
$Adresse = "https://files.certum.eu/software/SimplySignDesktop/Windows/$Fassung/SimplySignDesktop-$Fassung-64-bit-en.msi"
$Summe = 'CE2B38EF0124A574BC08E5558726099CAAC79A7C58B8D3D712F629371FE1BCB7'

$Email = $env:CERTUM_EMAIL
$Otpauth = $env:CERTUM_OTPAUTH
if (-not $Email -or -not $Otpauth) {
    throw 'CERTUM_EMAIL oder CERTUM_OTPAUTH fehlt (GitHub-Umgebung "signatur").'
}

# -- 1. SimplySign Desktop ----------------------------------------------------
$msi = Join-Path ([IO.Path]::GetTempPath()) "SimplySignDesktop-$Fassung.msi"
for ($i = 1; $i -le 3; $i++) {
    try { Invoke-WebRequest -Uri $Adresse -OutFile $msi -TimeoutSec 180 -UseBasicParsing; break }
    catch { if ($i -eq 3) { throw }; Start-Sleep -Seconds (10 * $i) }
}
$ist = (Get-FileHash -LiteralPath $msi -Algorithm SHA256).Hash
if ($ist -ne $Summe) { throw "SimplySign $Fassung`: Pruefsumme $ist statt $Summe" }
$sig = Get-AuthenticodeSignature -LiteralPath $msi
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Asseco|Certum') {
    throw "SimplySign $Fassung`: Signatur $($sig.Status), $($sig.SignerCertificate.Subject)"
}
$p = Start-Process msiexec.exe -PassThru -Wait -ArgumentList @(
    '/i', "`"$msi`"", '/quiet', '/norestart', 'ALLUSERS=1', 'REBOOT=ReallySuppress')
if ($p.ExitCode -notin 0, 3010) { throw "msiexec: Rueckgabe $($p.ExitCode)" }
Remove-Item -LiteralPath $msi -Force

$exe = Get-ChildItem "$env:ProgramFiles\Certum", "${env:ProgramFiles(x86)}\Certum" `
    -Recurse -Filter SimplySignDesktop.exe -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $exe) { throw 'SimplySignDesktop.exe nach der Installation nicht gefunden' }

# Kein Anmeldefenster, nichts merken; beim Trennen das Zertifikat abmelden.
$reg = 'HKCU:\Software\Certum\SimplySign'
New-Item -Path $reg -Force | Out-Null
foreach ($w in @{ ShowLoginDialogOnStart = 0; ShowLoginDialogOnAppRequest = 0;
                  RememberLastUserName = 0; Autostart = 0;
                  UnregisterCertificatesOnDisconnect = 1; RememberPINinCSP = 1;
                  ForgetPINinCSPonDisconnect = 1 }.GetEnumerator()) {
    New-ItemProperty -Path $reg -Name $w.Key -Value $w.Value -PropertyType DWord -Force | Out-Null
}

# -- 2. Code nach RFC 6238 ----------------------------------------------------
$uri = [Uri]$Otpauth
if ($uri.Scheme -ne 'otpauth' -or $uri.Host -ne 'totp') { throw 'CERTUM_OTPAUTH ist keine otpauth://totp/-Zeile' }
$teile = @{}
foreach ($t in $uri.Query.TrimStart('?').Split('&')) {
    $kv = $t.Split('=', 2)
    if ($kv.Count -eq 2) { $teile[$kv[0].ToLower()] = [Uri]::UnescapeDataString($kv[1]) }
}
if (-not $teile['secret']) { throw 'CERTUM_OTPAUTH ohne secret' }
$verfahren = if ($teile['algorithm']) { $teile['algorithm'].ToUpper() } else { 'SHA1' }
$stellen = if ($teile['digits']) { [int]$teile['digits'] } else { 6 }
$takt = if ($teile['period']) { [int]$teile['period'] } else { 30 }
Write-Host "TOTP: $verfahren, $stellen Stellen, $takt s"

. (Join-Path $PSScriptRoot 'totp.ps1')
Totp-Selbsttest
$schluessel = Base32-Bytes $teile['secret']
function Code([long]$zaehler) { return Totp-Code $schluessel $zaehler $verfahren $stellen }

function Zertifikat {
    @(Get-ChildItem Cert:\CurrentUser\My -ErrorAction SilentlyContinue | Where-Object {
        $_.Issuer -match 'Certum' -and $_.NotAfter -gt (Get-Date) -and
        ($_.EnhancedKeyUsageList.ObjectId -contains '1.3.6.1.5.5.7.3.3')
    })
}

# -- 3. Anmelden und auf das Zertifikat warten --------------------------------
# Ein Code je Takt, mindestens 20 s Rest, nie zweimal derselbe Takt.
$benutzt = -1
function Naechster-Code {
    do {
        $jetzt = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
        $z = [math]::Floor($jetzt / $takt)
        $rest = $takt - ($jetzt % $takt)
        if ($z -eq $script:benutzt -or $rest -lt 20) { Start-Sleep -Seconds ([math]::Max(1, $rest)) }
    } while ($z -eq $script:benutzt -or $rest -lt 20)
    $script:benutzt = $z
    return (Code $z)
}

function Warte-Zertifikat([int]$sekunden) {
    $bis = (Get-Date).AddSeconds($sekunden)
    do {
        $g = @(Zertifikat)
        if ($g.Count -gt 0) { return , $g }
        Start-Sleep -Seconds 2
    } while ((Get-Date) -lt $bis)
    return , @()
}

# Nur Titel und Prozessnamen, nie Inhalte: zur Diagnose, wenn nichts kommt.
function Zeige-Fenster {
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'SimplySign' } |
        ForEach-Object { Write-Host "  Prozess $($_.ProcessName) ($($_.Id)), Fenster: '$($_.MainWindowTitle)'" }
}

# Diagnose, wenn nichts kam: was SimplySign in seinen Fenstern sagt und was in
# seinen Protokollen steht. Mail und sechsstellige Zahlen werden ersetzt, bevor
# etwas ins (oeffentliche) Protokoll geht.
function Ohne-Geheimes([string]$t) {
    if ($Email) { $t = $t.Replace($Email, '<mail>') }
    return ($t -replace '\b\d{6}\b', '<code>')
}
function Zeige-Diagnose {
    Write-Host '-- Diagnose SimplySign --'
    try {
        Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
        $wurzel = [System.Windows.Automation.AutomationElement]::RootElement
        $alle = [System.Windows.Automation.Condition]::TrueCondition
        foreach ($p in @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'SimplySign' })) {
            $bed = New-Object System.Windows.Automation.PropertyCondition(
                [System.Windows.Automation.AutomationElement]::ProcessIdProperty, $p.Id)
            foreach ($f in @($wurzel.FindAll([System.Windows.Automation.TreeScope]::Children, $bed))) {
                Write-Host "  Fenster: '$(Ohne-Geheimes $f.Current.Name)'"
                foreach ($e in @($f.FindAll([System.Windows.Automation.TreeScope]::Descendants, $alle))) {
                    $n = $e.Current.Name
                    if ($n -and $n.Trim()) { Write-Host "    [$($e.Current.ControlType.ProgrammaticName)] $(Ohne-Geheimes $n)" }
                }
            }
        }
    } catch { Write-Host "  UI-Automation: $($_.Exception.Message)" }
    foreach ($d in @("$env:APPDATA\Certum", "$env:LOCALAPPDATA\Certum", "$env:ProgramData\Certum", "$env:TEMP")) {
        if (-not (Test-Path $d)) { continue }
        Get-ChildItem $d -Recurse -File -Include *.log, *.txt -ErrorAction SilentlyContinue |
            Where-Object { $_.FullName -match 'Certum|SimplySign|proCertum' } | Select-Object -First 5 | ForEach-Object {
                Write-Host "  Protokoll $($_.FullName):"
                Get-Content $_.FullName -Tail 25 -ErrorAction SilentlyContinue |
                    ForEach-Object { Write-Host "    $(Ohne-Geheimes $_)" }
            }
    }
    foreach ($dienst in 'SCardSvr', 'CertPropSvc') {
        $sv = Get-Service $dienst -ErrorAction SilentlyContinue
        Write-Host "  Dienst ${dienst}: $(if ($sv) { $sv.Status } else { 'fehlt' })"
    }
    Write-Host "  Zertifikate CurrentUser\My: $(@(Get-ChildItem Cert:\CurrentUser\My).Count)"
    Write-Host "  Uhrzeit UTC: $([DateTime]::UtcNow.ToString('HH:mm:ss'))"
}

# Erst ohne Argumente starten, damit der Dienst im Hintergrund laeuft; die
# Vorlage jay0lee/certum-cloud-code-sign startet immer zuerst so. Bis 3.0.0
# kam `/autologin` auf einen kalten Start, und kein Zertifikat erschien
# (Probelauf 3.0.0, drei Versuche).
Start-Process -FilePath $exe.FullName | Out-Null
Start-Sleep -Seconds 8
Zeige-Fenster

$gefunden = @()
for ($versuch = 1; $versuch -le 3 -and $gefunden.Count -eq 0; $versuch++) {
    $code = Naechster-Code
    Write-Host "Anmeldung mit /autologin, Versuch $versuch"
    Start-Process -FilePath $exe.FullName -ArgumentList @('/autologin', $Email, $code) | Out-Null
    $gefunden = Warte-Zertifikat 45
    if ($gefunden.Count -eq 0) { Zeige-Fenster }
}

# Ersatzweg wie bei beiden Vorlagen: das Anmeldefenster von Hand fuellen.
# Werte ueber die Zwischenablage, damit keine Sonderzeichen als Tasten
# gelesen werden; danach wird die Zwischenablage geleert.
Add-Type -AssemblyName System.Windows.Forms
Add-Type -Namespace Maschera -Name Fenster -MemberDefinition @'
[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hWnd, out uint pid);
'@
# Getippt wird nur, wenn das Fenster von SimplySign wirklich vorne ist. Auf dem
# Laeufer startet manchmal Edge von selbst; liegt es davor, gehen Mail und Code
# ins Leere, und die Anmeldung scheitert ohne Fehlermeldung.
function Ist-Vorne([int]$id) {
    for ($i = 0; $i -lt 10; $i++) {
        Get-Process -Name msedge -ErrorAction SilentlyContinue |
            Stop-Process -Force -ErrorAction SilentlyContinue
        $null = $shell.AppActivate($id)
        Start-Sleep -Milliseconds 500
        [uint32]$vorne = 0
        $null = [Maschera.Fenster]::GetWindowThreadProcessId([Maschera.Fenster]::GetForegroundWindow(), [ref]$vorne)
        if ($vorne -eq $id) { return $true }
    }
    Write-Host "  SimplySign kommt nicht nach vorne, dort steht Prozess $vorne"
    return $false
}
for ($versuch = 1; $versuch -le 2 -and $gefunden.Count -eq 0; $versuch++) {
    Write-Host "Anmeldung ueber das Fenster, Versuch $versuch"
    & $exe.FullName /close 2>$null
    Start-Sleep -Seconds 3
    Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match 'SimplySign' } |
        Stop-Process -Force -ErrorAction SilentlyContinue
    New-ItemProperty -Path $reg -Name ShowLoginDialogOnStart -Value 1 -PropertyType DWord -Force | Out-Null
    Start-Process -FilePath $exe.FullName | Out-Null
    $fenster = $null
    $bis = (Get-Date).AddSeconds(30)
    while (-not $fenster -and (Get-Date) -lt $bis) {
        Start-Sleep -Seconds 1
        $fenster = Get-Process -ErrorAction SilentlyContinue |
            Where-Object { $_.ProcessName -match 'SimplySign' -and $_.MainWindowTitle -match 'SimplySign|Log ?in|Sign ?in' } |
            Select-Object -First 1
    }
    Zeige-Fenster
    if (-not $fenster) { continue }
    $shell = New-Object -ComObject WScript.Shell
    if (-not (Ist-Vorne $fenster.Id)) { continue }
    Set-Clipboard -Value $Email
    [System.Windows.Forms.SendKeys]::SendWait('^a{DEL}^v')
    Start-Sleep -Milliseconds 300
    [System.Windows.Forms.SendKeys]::SendWait('{TAB}')
    $code = Naechster-Code
    if (-not (Ist-Vorne $fenster.Id)) { continue }
    Set-Clipboard -Value $code
    [System.Windows.Forms.SendKeys]::SendWait('^a{DEL}^v')
    Start-Sleep -Milliseconds 300
    [System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
    Set-Clipboard -Value ' '
    $gefunden = Warte-Zertifikat 45
    if ($gefunden.Count -eq 0) {
        Zeige-Fenster
        Zeige-Diagnose
        [System.Windows.Forms.SendKeys]::SendWait('{ENTER}')
    }
}
if ($gefunden.Count -eq 0) {
    Zeige-Diagnose
    throw 'Nach allen Anmeldungen kein Certum-Zertifikat im Speicher'
}

$daumen = $env:CERTUM_THUMBPRINT
if ($daumen) {
    if (-not ($gefunden | Where-Object Thumbprint -eq $daumen)) { throw "Zertifikat $daumen nicht da" }
} elseif ($gefunden.Count -gt 1) {
    throw "Mehrere Certum-Zertifikate; CERTUM_THUMBPRINT in der Umgebung setzen: $($gefunden.Thumbprint -join ', ')"
} else {
    $daumen = $gefunden[0].Thumbprint
}
$zert = $gefunden | Where-Object Thumbprint -eq $daumen | Select-Object -First 1
$ende = $zert.NotAfter.ToString('yyyy-MM-dd')
Write-Host "Zertifikat: $($zert.Subject), gueltig bis $ende, $daumen"
if ($zert.NotAfter -lt (Get-Date).AddDays(30)) {
    Write-Host "::warning title=Certum::Das Zertifikat laeuft am $ende ab"
}

$signtool = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\10.*\x64\signtool.exe" |
    Sort-Object { [version]$_.Directory.Parent.Name } -Descending | Select-Object -First 1
if (-not $signtool) { throw 'signtool.exe nicht gefunden' }
"MASCHERA_SIGNTOOL=$($signtool.FullName)" | Out-File -FilePath $env:GITHUB_ENV -Append -Encoding utf8
"MASCHERA_SIGNATUR=$daumen" | Out-File -FilePath $env:GITHUB_ENV -Append -Encoding utf8
