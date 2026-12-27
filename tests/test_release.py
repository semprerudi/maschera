"""Der Weg vom Commit zum Release: Pruefungen, Signatur, Uebergabe der Bauten.

    python3 tests/test_release.py

Die Punktnummern sind die aus `test_fenster.py`, woraus diese Datei seit 3.1.0
herausgeloest ist (Gegenpruefung G20).
"""
import os
import re
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent

# VOR jedem Import aus `core`: nie die Einstellungen des Anwenders.
_temp = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = _temp.name

sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


print("37. Gesamtanalyse 1.12.2026 (G5): ruff mit festen Regeln und festem Job")
_vor37 = len(failures)
import tomllib as _toml37
_py37 = _toml37.loads((WURZEL / "pyproject.toml").read_text(encoding="utf-8"))
_wahl37 = set(_py37.get("tool", {}).get("ruff", {}).get("lint", {}).get("select", []))
check({"F", "E9", "E402", "BLE001", "RUF100", "ANN", "B", "PLE"} <= _wahl37,
      f"pyproject.toml: ruff prueft nicht alle vereinbarten Klassen: {_wahl37}")
# Seit 2.8.0 (G5): ausgenommen ist nur, was begruendet ist.
_aus37 = set(_py37.get("tool", {}).get("ruff", {}).get("lint", {}).get("ignore", []))
check(_aus37 <= {"ANN401", "B904"}, f"pyproject.toml: unbegruendete Ausnahmen in ruff: {_aus37}")
import yaml as _yaml37
_tw37 = _yaml37.safe_load((WURZEL / ".github/workflows/tests.yml").read_text(encoding="utf-8"))
_lauf37 = " ".join(_st.get("run", "") for _st in _tw37.get("jobs", {}).get("ruff", {}).get("steps", []))
# Seit 3.0.0 aus der Sperrliste mit Pruefsumme (Scorecard), die ruff fest traegt.
_wz37 = (WURZEL / "tools/paket/sperre/werkzeuge.txt").read_text(encoding="utf-8")
check(re.search(r"--require-hashes[^\n]*sperre/werkzeuge\.txt", _lauf37)
      and re.search(r"(?m)^ruff==\d+\.\d+\.\d+ ", _wz37) and "ruff check" in _lauf37,
      "tests.yml: kein Job ruff mit fester Fassung aus sperre/werkzeuge.txt")
# ausliefern.fish laesst lokal dieselbe Fassung laufen und muss sie dort
# lesen, wo tests.yml sie holt (bis 3.0.0 suchte es in tests.yml und hielt).
# Im oeffentlichen Paket fehlt ausliefern.fish (es nennt den Server).
_ausf37 = WURZEL / "tools/ausliefern.fish"
if _ausf37.exists():
    check("ruff==[0-9.]+' < tools/paket/sperre/werkzeuge.txt"
          in _ausf37.read_text(encoding="utf-8"),
          "ausliefern.fish liest die ruff-Fassung nicht aus sperre/werkzeuge.txt")
if len(failures) == _vor37:
    print("   OK   F, E9, E402, BLE001, RUF100, ANN, B, PLE; Job ruff mit fester Fassung")

print("\n40. Testlaeufer: --nur waehlt aus, --streng macht Uebersprungenes zum Fehler")
# Gesamtanalyse G18: ein Lauf mit uebersprungenen Pruefungen endete mit 0
# und sah in der CI gruen aus. Dort ist das gewollt (kein Modell, keine
# Namenslisten), vor einer Auslieferung nicht. Am Verhalten geprueft: ohne
# `node` im Pfad wird die Oberflaechenpruefung uebersprungen.
_vor40 = len(failures)
import subprocess as _sp40
import tempfile as _tf40
with _tf40.TemporaryDirectory() as _leer40:
    _env40 = {**os.environ, "PATH": _leer40}
    _lauf40 = lambda *a: _sp40.run(
        [sys.executable, str(WURZEL / "tools/run_tests.py"), "--nur", "Oberflaechenlogik", *a],
        cwd=WURZEL, env=_env40, capture_output=True, text=True)
    _mild40, _streng40 = _lauf40(), _lauf40("--streng")
    _neben40 = _lauf40("--streng", "--neben", "3")
check(_mild40.returncode == 0 and "uebersprungen" in _mild40.stdout,
      f"ohne --streng: rc={_mild40.returncode}, {_mild40.stdout[-200:]!r}")
check(_streng40.returncode == 1, f"mit --streng: rc={_streng40.returncode} statt 1")
check("Alle 1 Pruefungen" not in _mild40.stdout and "1 uebersprungen" in _mild40.stdout,
      "--nur waehlte nicht genau eine Pruefung")
# Nebeneinander darf nichts verloren gehen: weder ein roter Lauf noch eine Pruefung.
check(_neben40.returncode == 1 and "1 uebersprungen" in _neben40.stdout,
      f"--neben verschluckt ein Ergebnis: rc={_neben40.returncode}")
_viele40 = _sp40.run([sys.executable, str(WURZEL / "tools/run_tests.py"), "--nur", "test_gold", "--neben", "3"],
                     cwd=WURZEL, capture_output=True, text=True).stdout
_da40 = sorted(p.name for p in (WURZEL / "tests").glob("test_gold*.py"))
check(sorted(re.findall(r"tests/(test_gold\w*\.py)", _viele40)) == _da40, f"--neben liess Pruefungen aus: {_viele40}")
_allein40 = re.search(r"ALLEIN = \{(.*?)\}", (WURZEL / "tools/run_tests.py").read_text(encoding="utf-8"), re.S)
check(_allein40 is not None, "run_tests.py: ALLEIN fehlt")
for _p40 in re.findall(r'"([^"]+)"', _allein40[1] if _allein40 else ""):
    check((WURZEL / _p40).is_file(), f"ALLEIN nennt {_p40}, die es nicht gibt")
if len(failures) == _vor40:
    print("   OK   --nur waehlt aus, Ueberspringen ist mit --streng ein Fehler, --neben verliert nichts")

print("\n45. Die Pruefungen laufen auf den Fassungen, die ausgeliefert werden")
# Bis 2.8 installierte der Testjob die Untergrenzen, also das Neueste von PyPI:
# gruene Pruefungen sagten nichts ueber das Paket, und transformers 5.26 kam
# mit `kernels` erst am Release 2.7.0 an (Gegenpruefung, O8-G4). Seit 2.9.0
# installiert der Job `tests` wie `tools/paket/Dockerfile`; ein zweiter Job
# `neueste` prueft das Neueste, warnt nur und laeuft nicht im Release.
_vor45 = len(failures)
_ty45 = re.sub(r"\\\n\s*", " ", (WURZEL / ".github/workflows/tests.yml").read_text(encoding="utf-8"))
_jobs45 = re.split(r"(?m)^  (?=[a-z][a-z0-9_-]*:\s*$)", _ty45.split("\njobs:\n", 1)[1])
_job45 = {j.split(":", 1)[0]: j for j in _jobs45 if j.strip()}
check(set(_job45) == {"tests", "ruff", "neueste", "firefox"},
      f"tests.yml: Jobs {sorted(_job45)} statt tests, ruff, neueste, firefox")
_t45 = _job45.get("tests", "")
for _liste45 in ("linux-torch", "linux-onnx", "pdf"):
    check(re.search(r"--require-hashes[^\n]*sperre/" + _liste45 + r"\.txt", _t45) is not None,
          f"tests.yml, Job tests: sperre/{_liste45}.txt nicht mit --require-hashes")
check(re.search(r"pip install --require-hashes --no-deps --no-index --find-links /tmp/torch\s+"
                r"-r tools/paket/sperre/linux-torch\.txt", _t45) is not None,
      "tests.yml, Job tests: torch nicht ohne Index aus dem geprueften Download")
check(not re.search(r"requirements(-paket|-pdf)?\.txt", _t45),
      "tests.yml, Job tests: installiert noch aus einer offenen Liste")
_schritte45 = re.findall(r"- name: ([^\n]+)", _t45)
check("Fassungen wie im Paket" in _schritte45 and _schritte45[-1] == "Pruefungen"
      and _schritte45.index("Fassungen wie im Paket") == len(_schritte45) - 2,
      f"tests.yml, Job tests: Fassungsabgleich nicht direkt vor den Pruefungen ({_schritte45})")
check(all(f"sperre/{_l}" in _t45 for _l in ("linux-onnx.txt", "linux-torch.txt", "pdf.txt"))
      and "sys.exit(1 if falsch else 0)" in _t45,
      "tests.yml: der Fassungsabgleich liest nicht alle drei Sperrlisten oder haelt nicht an")
_n45 = _job45.get("neueste", "")
for _name45 in ("neueste", "firefox"):  # beide warnen nur (`firefox` seit 3.5.0)
    _j45 = _job45.get(_name45, "")
    check("continue-on-error: true" in _j45,
          f"tests.yml, Job {_name45}: haelt den Lauf an (continue-on-error fehlt)")
    check("if: github.event_name == 'pull_request' || github.ref == 'refs/heads/main'" in _j45,
          f"tests.yml, Job {_name45}: laeuft auch im Release")
check("--require-hashes" not in _n45 and "requirements-onnx-export.txt" in _n45,
      "tests.yml, Job neueste: installiert nicht die neuesten Fassungen")
# Seit 3.0.0 (Scorecard PinnedDependencies): jedes `pip install` in den
# Workflows prueft Pruefsummen. Ausgenommen nur der Job `neueste`, der mit
# Absicht das Neueste holt und nur warnt.
for _wf45 in sorted((WURZEL / ".github/workflows").glob("*.yml")):
    _q45 = re.sub(r"\\\n\s*", " ", _wf45.read_text(encoding="utf-8"))
    if _wf45.name == "tests.yml":
        _q45 = "\n".join(v for k, v in _job45.items() if k != "neueste")
    for _z45 in re.findall(r"\bpip3? install\b[^\n]*", _q45):
        check("--require-hashes" in _z45,
              f"{_wf45.name}: pip install ohne Pruefsumme: {_z45.strip()[:80]}")
if len(failures) == _vor45:
    print("   OK   Job tests aus drei Sperrlisten mit Abgleich, Job neueste warnt nur, nicht im Release")

print("\n48. Windows wird im Release mit Certum signiert, das Geheimnis nur im Signier-Job")
# Seit 3.0.0 (S10). Der Bau laeuft ohne Geheimnis; nur `windows-signieren`
# steht in der Umgebung `signatur`. Das Anmeldeskript prueft den Installer
# von SimplySign doppelt und gibt weder Geheimnis noch Code aus.
_vor48 = len(failures)
_pk48 = (WURZEL / ".github/workflows/pakete.yml").read_text(encoding="utf-8")
_jobs48 = re.split(r"(?m)^  (?=[a-z][a-z0-9-]*:\n)", _pk48.split("\njobs:\n", 1)[1])
_job48 = {j.split(":", 1)[0]: j for j in _jobs48 if j.strip()}
_sig48 = _job48.get("windows-signieren", "")
check("environment: signatur" in _sig48 and "needs: windows" in _sig48
      and "if: inputs.signieren" in _sig48,
      "pakete.yml: kein Job windows-signieren in der Umgebung signatur nach dem Bau")
check(all("secrets.CERTUM" not in j for n, j in _job48.items() if n != "windows-signieren"),
      "pakete.yml: ein CERTUM-Geheimnis ausserhalb von windows-signieren")
check("--signieren" in _sig48 and "certum_anmelden.ps1" in _sig48,
      "pakete.yml: windows-signieren meldet nicht an oder signiert nicht")
_rel48 = (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8")
# Ob der Release-Lauf signiert, sagt Kapitel 12; release.yml folgt ihm
# (3.0.0 ging unsigniert hinaus, weil die Anmeldung bei Certum scheiterte).
_k12_48 = (WURZEL / "specs/12_pakete_release.md").read_text(encoding="utf-8")
_soll48 = "true" if re.search(r"seit \d+\.\d+\.\d+ signiert", _k12_48) else "false"
_ist48 = (_yaml37.safe_load(_rel48)["jobs"]["pakete"].get("with") or {}).get("signieren")
# Mit Nummer signiert, in der Probe nicht: dort gibt es keine Zugangsdaten.
check(_ist48 == ("${{ github.event_name == 'push' }}" if _soll48 == "true" else False),
      f"release.yml signieren: {_ist48}, Kapitel 12 sagt {_soll48}")
_ps48 = (WURZEL / "tools/paket/certum_anmelden.ps1").read_text(encoding="utf-8")
check("Get-FileHash" in _ps48 and "Get-AuthenticodeSignature" in _ps48
      and re.search(r"\$Summe = '[0-9A-F]{64}'", _ps48) is not None,
      "certum_anmelden.ps1: Installer ohne Pruefsumme oder Signaturpruefung")
check(not re.search(r"Write-(Host|Output)[^\n]*\$(Otpauth|Email|schluessel|teile\['secret'\])", _ps48)
      and not re.search(r"Write-(Host|Output)[^\n]*\(Code ", _ps48),
      "certum_anmelden.ps1: Geheimnis oder Code in der Ausgabe")
# Vor jedem Tippen: ist das Anmeldefenster vorne? (Edge lag am 27.12.2026 davor.)
check(re.findall(r"Ist-Vorne \$fenster\.Id\)\) \{ continue \}\n\s+Set-Clipboard -Value \$(\w+)", _ps48)
      == ["Email", "code"],
      "certum_anmelden.ps1: tippt, ohne zu pruefen, ob SimplySign vorne ist")
# G7 (12.12.2026): Inno Setup nur in fester Fassung, nirgends ungepinnt.
check(not re.search(r"choco install innosetup(?![^\n]*--version)", _pk48 + _rel48),
      "Workflow: Inno Setup ohne feste Fassung")
check(all("inno_setup.ps1" in _job48.get(n, "") for n in ("windows", "windows-signieren")),
      "pakete.yml: ein Windows-Job holt Inno Setup nicht ueber inno_setup.ps1")
_in48 = (WURZEL / "tools/paket/inno_setup.ps1").read_text(encoding="utf-8")
check(re.search(r"\$Fassung = '\d+\.\d+\.\d+'", _in48) is not None
      and "--version=$Fassung" in _in48 and "Get-AuthenticodeSignature" in _in48
      and "throw \"Inno Setup: Fassung" in _in48,
      "inno_setup.ps1: ohne feste Fassung, Fassungspruefung oder Signaturpruefung")
# Gegenpruefung Gemini 20.12.2026 (G14): auch WER signiert, und vor der Ausgabe.
_sg48 = re.search(r"Subject -notmatch '([^']+)'\) \{\s*throw", _in48)
check(_sg48 is not None
      and re.search(_sg48.group(1), "CN=Pyrsys B.V., O=Pyrsys B.V., S=Noord-Holland, C=NL")
      and not re.search(_sg48.group(1), "CN=Boese, O=Pyrsys BXVX, C=DE")
      and _in48.index("Subject -notmatch") < _in48.index("Write-Output \"Inno Setup $ist"),
      "inno_setup.ps1: Aussteller von ISCC.exe nicht geprueft")
_wb48 = (WURZEL / "tools/paket/windows_bauen.py").read_text(encoding="utf-8")
check('"/tr", ZEITSTEMPEL' in _wb48 and '"verify", "/pa", "/tw"' in _wb48,
      "windows_bauen.py: Signatur ohne Zeitstempel oder ohne Nachpruefung")
_iss48 = (WURZEL / "tools/paket/maschera.iss").read_text(encoding="utf-8")
check("SignTool=maschera" in _iss48 and "SignedUninstaller=yes" in _iss48,
      "maschera.iss: Installer oder Deinstallierer unsigniert")
if len(failures) == _vor48:
    print("   OK   Signier-Job nach dem Bau, Geheimnis nur dort, Installer doppelt geprueft, Zeitstempel")

print("\n50. Was release.yml nach dem Bau liest, raeumt der Bau nicht weg")
# Probelauf 3.0.0 (20.12.2026): seit v737 loeschte appimage_bauen.fish
# `dist/AppDir`, und glibc-Pruefung und SBOM in release.yml fanden nichts.
# Lokal lief das nie, auf GitHub erst beim naechsten Release. Dazu: die
# Fassung von Inno Setup kommt nicht allein aus ProductVersion (dort 0.0.0.0).
_vor50 = len(failures)
_rel50 = (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8")
_bau50 = (WURZEL / "tools/paket/appimage_bauen.fish").read_text(encoding="utf-8")
if "dist/AppDir" in _rel50:
    _schritt50 = _yaml37.safe_load(_rel50)["jobs"]["appimage"]["steps"]
    _env50 = next((st.get("env", {}) for st in _schritt50
                   if "appimage_bauen.fish" in st.get("run", "")), {})
    check("MASCHERA_APPDIR_BEHALTEN" in _env50,
          "release.yml liest dist/AppDir, baut aber ohne MASCHERA_APPDIR_BEHALTEN")
    check(re.search(r"case AppDir\s+set -q MASCHERA_APPDIR_BEHALTEN; and continue", _bau50),
          "appimage_bauen.fish raeumt AppDir auch mit MASCHERA_APPDIR_BEHALTEN weg")
check("FileVersion" in _in48 and "DisplayVersion" in _in48 and ".StartsWith(" not in _in48,
      "inno_setup.ps1: Fassung nur aus ProductVersion oder nur am Anfang verglichen")
# Der Installer nimmt das Modell dort, wo windows_bauen.py es ablegt
# (Probelauf 3.0.0: maschera.iss suchte noch unter runs\, «No files found»).
_wbz50 = re.search(r'maschera/(\w+)/\{MODELL\}', _wb48)
_iss50 = re.findall(r'_internal\\maschera\\(\w+)\\\*', _iss48)
check(_wbz50 is not None and _iss50 and set(_iss50) == {_wbz50.group(1)},
      f"maschera.iss sucht das Modell unter {_iss50}, windows_bauen.py legt es unter "
      f"{_wbz50.group(1) if _wbz50 else '?'} ab")
# Der Signier-Job laeuft in pakete.yml, aufgerufen aus release.yml: ohne
# `secrets: inherit` sind die Geheimnisse der Umgebung dort leer.
_pak50 = _yaml37.safe_load(_rel50)["jobs"]["pakete"]
check(_pak50.get("with", {}).get("signieren") is not True
      or _pak50.get("secrets") == "inherit",
      "release.yml ruft pakete.yml mit signieren, aber ohne secrets: inherit")
# Was maschera.iss aus dist/windows-bau liest, muss der Signier-Job mitbekommen:
# er schnuert den Installer neu, ohne den Bau (Probelauf 20.12.2026: die
# Drittlizenzen fehlten, ISCC brach ab).
_iss50 = (WURZEL / "tools/paket/maschera.iss").read_text(encoding="utf-8")
_pak50 = (WURZEL / ".github/workflows/pakete.yml").read_text(encoding="utf-8")
_hoch50 = re.search(r"name: MASCHERA-Windows-ordner\n\s+path: \|\n((?:\s+dist/\S+\n)+)", _pak50)
_pfade50 = set(re.findall(r"dist/windows-bau/(\S+)", _hoch50.group(1))) if _hoch50 else set()
_iss_bau50 = set(re.findall(r'Source: "\.\.\\\.\.\\dist\\windows-bau\\([^"]+)"', _iss50))
check(_hoch50 is not None and "dist/MASCHERA" in _pfade50
      and {x.replace("\\", "/") for x in _iss_bau50} <= _pfade50,
      f"Signier-Job bekommt nicht alles, was maschera.iss liest: {_iss_bau50} gegen {_pfade50}")
check(re.search(r"name: MASCHERA-Windows-ordner\n\s+path: dist/windows-bau\n", _pak50) is not None,
      "Signier-Job laedt den Ordner nicht nach dist/windows-bau")
# Die TOTP-Rechnung (20.12.2026): in PowerShell lieferte sie fuer die Normwerte
# 38197582 statt 46119246, und Certum lehnte jede Anmeldung ab. Seither in
# totp.ps1, vom Anmeldeskript eingebunden und vor dem ersten Code gegen RFC 6238
# geprueft; Python rechnet hier dieselben Normwerte nach, damit die Tabelle stimmt.
_cert50_vorab = (WURZEL / "tools/paket/certum_anmelden.ps1").read_text(encoding="utf-8")
_totp = (WURZEL / "tools/paket/totp.ps1").read_text(encoding="utf-8")
check(". (Join-Path $PSScriptRoot 'totp.ps1')" in _cert50_vorab
      and _cert50_vorab.index("Totp-Selbsttest") < _cert50_vorab.index("Base32-Bytes $teile"),
      "certum_anmelden.ps1: TOTP nicht aus totp.ps1 oder ohne Selbsttest vor dem ersten Code")
check("function Base32-Bytes" not in _cert50_vorab and "-shl" not in _totp,
      "TOTP-Rechnung doppelt oder wieder mit -shl (Typregeln von PowerShell)")
import base64 as _b64t, hmac as _hmt, struct as _stt
for _v, _sec, _a, _b in re.findall(r"'(SHA\d+)'\s*= @\('([A-Z2-7]+)', '(\d{8})', '(\d{8})'\)", _totp):
    _k = _b64t.b32decode(_sec + "=" * (-len(_sec) % 8))
    def _c(z, _k=_k, _v=_v):
        h = _hmt.new(_k, _stt.pack(">Q", z), _v.lower()).digest(); o = h[-1] & 15
        return str((_stt.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % 10**8).zfill(8)
    check(_c(1) == _a and _c(37037036) == _b, f"totp.ps1: Normwerte {_v} stimmen nicht")
check(len(re.findall(r"'(SHA\d+)'\s*= @\(", _totp)) == 3, "totp.ps1: nicht drei Verfahren im Selbsttest")
# certum_anmelden.ps1 laeuft unter StrictMode: ein Funktionsergebnis, dessen
# .Count gelesen wird, steht in @(...), sonst ist es leer $null.
_cert50 = (WURZEL / "tools/paket/certum_anmelden.ps1").read_text(encoding="utf-8")
check("StrictMode" in _cert50 and re.search(r"=\s*Zertifikat\)", _cert50) is None
      and "@(Zertifikat)" in _cert50,
      "certum_anmelden.ps1: Zertifikat ohne @(...) zugewiesen, .Count scheitert unter StrictMode")
if len(failures) == _vor50:
    print("   OK   AppDir bleibt im Release-Bau; Inno-Fassung genau; Modellpfad im Installer stimmt")

print("\n51. Windows: ohne Zutun ohne Administratorrechte, fuer den ganzen Rechner nur per Befehl")
# Organisationen verteilen den Installer mit `/ALLUSERS /VERYSILENT` (seit
# 3.1.0). Ohne die zweite Zeile uebergeht Inno den Schalter wortlos und legt
# MASCHERA in das Profil des Dienstkontos.
# `Name` ist im normalen Paket «MASCHERA» (test_grafikpaket, Punkt 3).
_iss51 = dict(re.findall(r"^(PrivilegesRequired\w*|DefaultDirName)=(\S+)", _iss50, re.M))
check(_iss51 == {"DefaultDirName": "{autopf}\\{#Name}", "PrivilegesRequired": "lowest",
                 "PrivilegesRequiredOverridesAllowed": "commandline"},
      f"Rechte des Installers: {_iss51}")
check("/ALLUSERS" in (WURZEL / "tools/paket/WINDOWS.md").read_text(encoding="utf-8"),
      "WINDOWS.md nennt den Befehl fuer Organisationen nicht")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Weg zum Release in Ordnung.")
