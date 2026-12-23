#!/usr/bin/env fish
# tools/gegenpruefung/neu.fish — ein Durchgang der Gegenpruefung.
#
#   fish tools/gegenpruefung/neu.fish --kandidat --bereich pdf
#   fish tools/gegenpruefung/neu.fish [tag] [pruefer-name]
#
#   --kandidat    der Stand, der als Naechstes hinausgeht: das oeffentliche
#                 Paket aus dem sauberen Arbeitsbaum (HEAD). So laeuft die
#                 Gegenpruefung VOR dem Release (AUSLIEFERN Abschnitt 2).
#   --bereich B   Bereiche der vertieften Pruefung, einer oder mehrere mit
#                 Komma (`api,muster,regeln`), oder `alle` fuer alle acht:
#                 pdf word mail api muster regeln oberflaeche pakete
#                 Mehrere arbeitet das pruefende Modell nacheinander ab, in
#                 EINEM Bericht (seit 28.11.2026: Einzelberichte je Bereich
#                 hiessen achtmal hin und her).
#   tag           ohne --kandidat: Release-Tag, Vorgabe der neueste auf GitHub
#   pruefer-name  steht im Dateinamen des Berichts, Vorgabe: gemini
#   --gesamt      Gesamtanalyse statt Bereiche: auftrag-gesamt.md (Code,
#                 Architektur, Tests, Doku, Lieferkette, GitHub, Hugging
#                 Face, Prozess). Mit Tag: prueft das Veroeffentlichte.
#   --seit C      Nachpruefung (mit --kandidat): nur, was sich seit Commit C
#                 geaendert hat, auftrag-nach.md. Legt den alten Stand nach
#                 vorher/ und alle Aenderungen nach aenderungen.diff.
#   --ordner O    Pruefordner statt ~/pruefung, etwa ~/pruefung-lokal fuer
#                 ein lokales Modell neben Antigravity. Eigenes venv und
#                 eigene Modellkopie; die Berichte gehen an denselben Ort.
#
# Ein zweites Modell (Gemini in Antigravity, ein lokales Modell) prueft den
# OEFFENTLICHEN Stand, nie diesen Arbeitsbaum: hier liegen interne Dokumente
# und Datensaetze. Es bekommt nur den Ordner ~/pruefung:
#
#   ~/pruefung/maschera/    der Stand, bei jedem Lauf ersetzt
#   ~/pruefung/venv/        Python-Umgebung fuer die Tests
#   ~/pruefung/auftrag.md   der Pruefauftrag, bei jedem Lauf neu kopiert
#   ~/pruefung/berichte/    Verweis auf ~/projekte/maschera-gegenpruefung/berichte:
#                           ein Bericht je Durchgang, reist mit PROJEKTE START/END
#
# Das Modell holt es einmal von Hugging Face nach
# ~/.local/share/maschera/modelle/ (Pruefsummen aus modell.json) und legt
# eine Kopie in den Klon unter runs/, wo das pruefende Modell sie findet.
#
# Nach dem Bericht: «Bericht pruefen» an Claude Code. Jeder Befund wird am
# Code nachgestellt; danach steht im Bericht die Zeile `Ausgewertet:`.
# `ausliefern.fish` haelt ohne ausgewerteten Bericht fuer einen Commit seit
# dem letzten Release an.

set -l BEREICHE pdf word mail api muster regeln oberflaeche pakete

argparse 'k/kandidat' 'b/bereich=' 'g/gesamt' 's/seit=' 'o/ordner=' -- $argv
or exit 1

set -l basis $HOME/pruefung
if set -q _flag_ordner
    set basis (path resolve -- $_flag_ordner)
    mkdir -p $basis; or exit 1
end
set -l hier (path dirname (path resolve (status filename)))
set -l projekt (path resolve $hier/../..)
set -l repo https://github.com/semprerudi/maschera
# Die Berichte liegen in ~/projekte, damit sie zwischen den Maschinen reisen;
# das pruefende Modell sieht nur ~/pruefung und schreibt ueber den Verweis.
set -l berichte $HOME/projekte/maschera-gegenpruefung/berichte

set -l bereich alle
if set -q _flag_bereich; and test "$_flag_bereich" != alle
    for b in (string split , -- $_flag_bereich)
        if not contains -- $b $BEREICHE
            echo "Unbekannter Bereich «$b». Moeglich: $BEREICHE oder alle"
            exit 1
        end
    end
    set bereich (string join ", " (string split , -- $_flag_bereich))
end
if test "$bereich" = alle
    set bereich (string join ", " $BEREICHE)
end
set -l auftrag auftrag.md
if set -q _flag_gesamt
    set auftrag auftrag-gesamt.md
    set bereich "Gesamtanalyse, zuerst Abschnitt 1a (Neues, Leckproben mit Dateien), dann Teile A bis L samt C1 (aktuelle Sicherheitsluecken)"
end

if set -q _flag_seit
    if not set -q _flag_kandidat; or set -q _flag_gesamt
        echo "--seit gilt nur mit --kandidat und ohne --gesamt."
        exit 1
    end
    git -C $projekt merge-base --is-ancestor $_flag_seit HEAD
    or begin; echo "«$_flag_seit» ist kein frueherer Stand."; exit 1; end
    set auftrag auftrag-nach.md
    set bereich "Nachpruefung seit "(git -C $projekt rev-parse --short $_flag_seit)", Teile N1 bis N6"
end

set -l wer gemini
set -l titel
set -l marke
set -l commit
set -l tag
if set -q _flag_kandidat
    test -n "$argv[1]"; and set wer $argv[1]
    # Nur ein sauberer Baum: das Paket kommt aus den Dateien, der Bericht
    # nennt den Commit. Beides muss dasselbe sein.
    if test -n "$(git -C $projekt status --porcelain --untracked-files=no)"
        echo "Der Arbeitsbaum hat ungesicherte Aenderungen. Erst committen."
        exit 1
    end
    set -l kurz (git -C $projekt rev-parse --short HEAD)
    set titel "Kandidat $kurz"
    set marke kandidat-$kurz
    set commit (git -C $projekt rev-parse HEAD)
else
    set tag $argv[1]
    if test -z "$tag"
        set tag (git ls-remote --tags --refs --sort=-v:refname $repo 'v*' \
            | head -1 | string replace -r '.*refs/tags/' '')
        or begin; echo "GitHub nicht erreichbar."; exit 1; end
    end
    test -n "$argv[2]"; and set wer $argv[2]
    set titel $tag
    set marke $tag
end

echo "== 1. Stand: $titel"
mkdir -p $berichte
if not test -L $basis/berichte
    if test -d $basis/berichte
        mv $basis/berichte/*.md $berichte/ 2>/dev/null
        rmdir $basis/berichte; or exit 1
    end
    ln -s $berichte $basis/berichte
end
cp $hier/$auftrag $basis/auftrag.md
rm -rf $basis/maschera
if set -q _flag_kandidat
    # Dasselbe Werkzeug, das den Ordner fuer GitHub fuellt: nichts Internes.
    python3 $projekt/tools/oeffentlich_paket.py --nach $basis/maschera >/dev/null
    or begin; echo "oeffentlich_paket.py meldet Fehler."; exit 1; end
else
    git -c advice.detachedHead=false clone --quiet --depth 1 --branch $tag $repo $basis/maschera
    or exit 1
    set commit (git -C $basis/maschera rev-parse HEAD)
end

rm -rf $basis/vorher $basis/aenderungen.diff
if set -q _flag_seit
    # Der alte Stand mit SEINEM Werkzeug: es weiss, was damals intern war.
    set -l baum (mktemp -d)
    git -C $projekt worktree add --quiet --detach $baum/alt $_flag_seit
    or exit 1
    # Die persoenlichen Muster liegen nicht in Git; ohne sie prueft das Werkzeug weniger.
    cp $projekt/VERBOTEN_INTERN.txt $baum/alt/ 2>/dev/null
    python3 $baum/alt/tools/oeffentlich_paket.py --nach $basis/vorher >/dev/null
    set -l rc $status
    git -C $projekt worktree remove --force $baum/alt
    rmdir $baum
    test $rc -eq 0; or begin; echo "oeffentlich_paket.py (alter Stand) meldet Fehler."; exit 1; end
    # Aus den zwei oeffentlichen Paketen, nie aus Git: so kann nichts Internes hinein.
    cd $basis; git diff --no-index --no-color vorher maschera > aenderungen.diff
end

echo "== 2. Python-Umgebung"
set -l py $basis/venv/bin/python
test -x $py; or uv venv --quiet $basis/venv; or exit 1
# torch nur fuer die CPU: spart mehrere GB gegenueber der CUDA-Fassung.
uv pip install --quiet --python $py \
    --extra-index-url https://download.pytorch.org/whl/cpu \
    --index-strategy unsafe-best-match \
    -r $basis/maschera/requirements.txt \
    -r $basis/maschera/requirements-dev.txt
or exit 1
# PyMuPDF ohne Abhaengigkeiten, wie in den Paketen (EN-033). Ohne diese Zeile
# blieb im venv 1.28.2 vom ersten Durchgang liegen.
if test -f $basis/maschera/requirements-pdf.txt
    uv pip install --quiet --python $py --no-deps \
        -r $basis/maschera/requirements-pdf.txt
    or exit 1
end

echo "== 3. Modell"
cd $basis/maschera
set -l ort ($py -c '
import sys
from core import modell
m = modell.manifest("ch")
ort = modell.modell_ziel(m["name"])
if not modell.vollstaendig(ort):
    print("hole", m["name"], "...", file=sys.stderr)
    modell.hole(m, ort)
print(ort)
')
or exit 1
# In den Klon, nach runs/: dort sucht MASCHERA zuerst, und das pruefende
# Modell sieht nur ~/pruefung. Beim ersten Durchgang lag es nur unter
# ~/.local/share und die Leckproben liefen ohne Modell.
mkdir -p $basis/maschera/runs
cp -r --reflink=auto $ort $basis/maschera/runs/
echo "liegt in $basis/maschera/runs/"(path basename $ort)
if set -q _flag_seit
    mkdir -p $basis/vorher/runs
    cp -r --reflink=auto $ort $basis/vorher/runs/
end

echo "== 4. Bericht"
set -l datei $basis/berichte/(date +%Y-%m-%d)-$marke-$wer.md
set -l n 2
while test -e $datei
    set datei $basis/berichte/(date +%Y-%m-%d)-$marke-$wer-$n.md
    set n (math $n + 1)
end
printf '# Gegenpruefung MASCHERA %s\n\nPruefer: %s\nDatum: %s\nCommit: %s\nSchwerpunkt: %s\n\n' \
    $titel $wer (date +%Y-%m-%d) $commit $bereich > $datei

echo
# Immer derselbe Satz an das pruefende Modell: alles Wechselnde steht in
# START.md (Berichtsdatei, Bereiche, Python). Kein Kopieren je Durchgang.
printf '%s\n' \
    "# Start der Gegenpruefung" "" \
    "1. Lies `auftrag.md` ganz und fuehre ihn aus." \
    "2. Bericht: `berichte/"(path basename $datei)"`. Die ersten Zeilen" \
    "   stehen schon da; nicht aendern, darunter schreiben." \
    "3. Schwerpunkt, nacheinander: $bereich." \
    "4. Python: `venv/bin/python`, Code in `maschera/`, Modell in `maschera/runs/`." \
    "5. Arbeite alles in einem Zug ab, ohne Rueckfrage. Schreibe nach jedem" \
    "   Schwerpunkt den Zwischenstand in den Bericht." > $basis/START.md

echo "Bereit. Das pruefende Modell im Ordner $basis starten und sagen:"
echo
echo "  Lies START.md und fuehre es aus."
