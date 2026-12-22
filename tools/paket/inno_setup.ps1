# Inno Setup in einer festen Fassung (Gegenpruefung Gemini 12.12.2026, G7).
#
# Bis dahin holte der Bau- und der Signier-Job «choco install innosetup» ohne
# Fassung: welche kam, entschied der Tag des Laufs. Jetzt gilt eine Fassung.
# Die Windows-Laeufer bringen Inno Setup mit; stimmt die Fassung, wird nichts
# geholt. Sonst holt Chocolatey genau diese Fassung (das Paket traegt die
# Pruefsumme des Installers und prueft sie). Danach muss ISCC.exe diese
# Fassung melden und gueltig signiert sein, sonst bricht der Lauf ab.

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$Fassung = '6.7.1'
$Ort = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'

# ISCC.exe meldet als ProductVersion «0.0.0.0» (Probelauf 3.0.0, 20.12.2026).
# Deshalb der Reihe nach: FileVersion, ProductVersion, der Uninstall-Eintrag,
# den der Installer von Inno Setup schreibt. Die erste echte Angabe gilt.
function Fassung-Von([string]$Pfad) {
    if (-not (Test-Path -LiteralPath $Pfad)) { return '' }
    $info = (Get-Item -LiteralPath $Pfad).VersionInfo
    $kandidaten = @($info.FileVersion, $info.ProductVersion)
    foreach ($schluessel in @(
            'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1',
            'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Inno Setup 6_is1')) {
        $eintrag = Get-ItemProperty -LiteralPath $schluessel -ErrorAction SilentlyContinue
        if ($eintrag -and ($eintrag.PSObject.Properties.Name -contains 'DisplayVersion')) {
            $kandidaten += $eintrag.DisplayVersion
        }
    }
    Write-Output "Fassungsangaben: $($kandidaten -join ' | ')" | Out-Host
    foreach ($k in $kandidaten) {
        if ($k -and ($k -replace '[^0-9.]', '') -notmatch '^0(\.0)*$') { return ($k -replace '[^0-9.]', '') }
    }
    return ''
}

# Genau diese Fassung, nicht nur derselbe Anfang (6.7.10 waere sonst gut;
# Gegenlese 3.0.0, R9). Eine vierte Stelle (6.7.1.0) ist erlaubt.
function Passt([string]$Ist) {
    return $Ist -match ('^' + [regex]::Escape($Fassung) + '(\.0)?$')
}

if (-not (Passt (Fassung-Von $Ort))) {
    choco install innosetup --version=$Fassung --allow-downgrade --no-progress -y
    if ($LASTEXITCODE -ne 0) { throw "choco: Rueckgabe $LASTEXITCODE" }
}
$ist = Fassung-Von $Ort
if (-not (Passt $ist)) {
    throw "Inno Setup: Fassung '$ist' statt $Fassung"
}
$sig = Get-AuthenticodeSignature -LiteralPath $Ort
if ($sig.Status -ne 'Valid') {
    throw "Inno Setup: Signatur von ISCC.exe $($sig.Status)"
}
# Wer signiert, nicht nur dass (Gegenpruefung Gemini 20.12.2026, G14): ein
# kompromittiertes Paket mit irgendeinem gueltigen Zertifikat kaeme sonst
# durch. Inno Setup signiert seit 6.x als Pyrsys B.V. (Lauf vom 20.12.2026).
if ($sig.SignerCertificate.Subject -notmatch '(^|, )O=Pyrsys B\.V\.(,|$)') {
    throw "Inno Setup: ISCC.exe signiert von $($sig.SignerCertificate.Subject), erwartet Pyrsys B.V."
}
Write-Output "Inno Setup $ist, signiert von $($sig.SignerCertificate.Subject)"
