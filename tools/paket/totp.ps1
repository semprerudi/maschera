# TOTP nach RFC 6238 fuer certum_anmelden.ps1, eigene Datei, damit der
# Selbsttest ohne Geheimnis und ohne Bau laufen kann.
#
# Bis 20.12.2026 stand die Rechnung direkt im Anmeldeskript und lieferte fuer
# die Testwerte der Norm 38197582 statt 46119246: Certum lehnte jede Anmeldung
# vom Laeufer mit "Invalid user name or token" ab, waehrend derselbe Code von
# Hand ging. Darum rechnet hier alles ausdruecklich in [long], ohne sich auf die
# Typregeln der Bitoperatoren von PowerShell zu verlassen.

function Base32-Bytes([string]$s) {
    $abc = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'
    $s = $s.ToUpper().TrimEnd('=').Replace(' ', '')
    [long]$bits = 0; [long]$wert = 0
    $aus = New-Object System.Collections.Generic.List[byte]
    foreach ($c in $s.ToCharArray()) {
        [long]$i = $abc.IndexOf($c); if ($i -lt 0) { throw 'secret ist kein Base32' }
        $wert = ($wert * 32 + $i) % 65536; $bits += 5
        if ($bits -ge 8) {
            $bits -= 8
            $aus.Add([byte]([math]::Floor($wert / [math]::Pow(2, $bits)) % 256))
        }
    }
    return , $aus.ToArray()
}

function Totp-Code([byte[]]$k, [long]$zaehler, [string]$v, [int]$st) {
    $hm = switch ($v) {
        'SHA1' { [Security.Cryptography.HMACSHA1]::new($k) }
        'SHA256' { [Security.Cryptography.HMACSHA256]::new($k) }
        'SHA512' { [Security.Cryptography.HMACSHA512]::new($k) }
        default { throw "TOTP-Verfahren $v unbekannt" }
    }
    $b = [byte[]]::new(8)
    [long]$rest = $zaehler
    for ($j = 7; $j -ge 0; $j--) { $b[$j] = [byte]($rest % 256); $rest = [math]::Floor($rest / 256) }
    $h = $hm.ComputeHash($b); $hm.Dispose()
    [int]$o = $h[$h.Length - 1] % 16
    [long]$n = ([long]($h[$o] % 128)) * 16777216 + ([long]$h[$o + 1]) * 65536 +
               ([long]$h[$o + 2]) * 256 + [long]$h[$o + 3]
    [long]$mod = [long][math]::Pow(10, $st)
    return ($n % $mod).ToString().PadLeft($st, '0')
}

# RFC 6238 Anhang B: Zeit 59 s und 1111111109 s, 8 Stellen, Takt 30 s.
function Totp-Selbsttest {
    $rfc = [ordered]@{
        'SHA1'   = @('GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ', '94287082', '07081804')
        'SHA256' = @('GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQGEZA', '46119246', '68084774')
        'SHA512' = @('GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQGEZDGNA', '90693936', '25091201')
    }
    foreach ($v in $rfc.Keys) {
        $k = Base32-Bytes $rfc[$v][0]
        $a = Totp-Code $k 1 $v 8
        $b = Totp-Code $k 37037036 $v 8
        if ($a -ne $rfc[$v][1] -or $b -ne $rfc[$v][2]) {
            throw "TOTP-Selbsttest $v falsch: $a/$b statt $($rfc[$v][1])/$($rfc[$v][2]) (Schluessel $($k.Length) Byte)"
        }
    }
    Write-Host 'TOTP-Selbsttest nach RFC 6238: SHA1, SHA256, SHA512 richtig'
}
