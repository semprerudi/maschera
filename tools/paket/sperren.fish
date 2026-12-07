#!/usr/bin/env fish
# Sperrlisten mit Pruefsummen fuer jedes ausgelieferte Paket (G8, Ge12).
#
#     fish tools/paket/sperren.fish
#
# Die Listen `requirements-*.txt` sagen, was gebraucht wird, mit
# Untergrenzen. Die Sperrlisten in `tools/paket/sperre/` sagen, was
# genau installiert wird: jede Fassung fest, jedes Rad mit sha256. Die
# Bauwege installieren mit `--require-hashes --no-deps`; ein Rad, das
# morgen unter derselben Fassung anders aussieht, bricht den Bau ab.
#
# Neu erzeugen, wenn sich eine `requirements-*.txt` aendert oder eine
# neue Fassung hinein soll (Dependabot, Sicherheitsluecke). Danach bauen
# und messen wie sonst auch. `tests/test_fenster.py` Punkt 44 prueft,
# dass jede Sperrliste zur Liste passt, aus der sie kommt, und dass kein
# Bauweg an ihr vorbei installiert.
#
#   Sperrliste            Quelle                          Bauweg
#   linux-paket.txt       requirements-paket.txt          Docker
#   linux-appimage.txt    requirements-appimage.txt       AppImage
#   linux-onnx.txt        requirements-onnx-export.txt    pakete.yml onnx-export
#   linux-torch.txt       torch aus requirements-paket    die drei oben
#   windows.txt           requirements-windows.txt        pakete.yml windows
#   windows-torch.txt     torch aus requirements-windows  pakete.yml windows
#   macos.txt             requirements-macos.txt          pakete.yml macos
#   macos-intel.txt       requirements-macos-intel-bau    pakete.yml macos-intel
#   macos-intel-numpy.txt numpy aus macos-intel.txt       pakete.yml macos-intel
#   pdf.txt               requirements-pdf.txt            alle ausser Intel-Mac
#   pdf-macos-intel.txt   requirements-pdf-macos-intel    pakete.yml macos-intel
#
# Getrennt aus drei Gruenden:
#   torch kommt unter Linux und Windows allein vom CPU-Index, alles andere
#   nur von PyPI (Kopf von `requirements-paket.txt`, Dependency Confusion).
#   Deshalb steht es dort in einer eigenen Liste und fehlt in den anderen.
#   PyMuPDF wird ohne Abhaengigkeiten installiert (EN-033).
#   numpy muss auf dem Intel-Mac das Rad fuer macOS 13 sein (Kopf von
#   `requirements-macos-intel.txt`); der Workflow holt es vorab.
# `kernels` fehlt ueberall: MASCHERA laedt mit `use_kernels=False` (Punkt 42).
#
# Die Plattformen: glibc 2.34 unter Linux (PyQt6-WebEngine hat kein
# aelteres Rad; Debian im Abbild hat 2.41), macOS 14 fuer Apple Silicon und
# 13.4 fuer Intel, wie `MINIMUM` in macos_bauen.py.

set -g STAMM (realpath (dirname (status filename))/../..)
set -g ZIEL $STAMM/tools/paket/sperre
mkdir -p $ZIEL
or exit 1

set -l GRUND --python-version 3.13 --generate-hashes --no-header --quiet \
    --no-annotate --no-emit-package kernels
set -l LINUX --python-platform x86_64-manylinux_2_34
set -l WINDOWS --python-platform x86_64-pc-windows-msvc
set -l MAC --python-platform aarch64-apple-darwin
set -l MACINTEL --python-platform x86_64-apple-darwin

function kopf -a datei quelle
    printf '%s\n' \
        "# ERZEUGT von tools/paket/sperren.fish aus $quelle." \
        "# Nicht von Hand aendern: neu erzeugen." \
        "" | cat - $datei >$datei.neu
    and mv $datei.neu $datei
end

# sperre <ziel> <quelle relativ zum Stamm> <uv-Argumente …>
function sperre -a ziel quelle
    echo "── $ziel"
    uv pip compile $STAMM/$quelle $argv[3..-1] -o $ZIEL/$ziel
    or exit 1
    kopf $ZIEL/$ziel $quelle
end

# einzeln <ziel> <paket> <aus Sperrliste> <Beschreibung> <uv-Argumente …>
# Ein Paket in genau der Fassung, die eine andere Aufloesung gewaehlt hat.
function einzeln -a ziel paket aus beschreibung
    echo "── $ziel"
    set -l zeile (string match -r "^$paket==\S+" <$aus)
    if test -z "$zeile"
        echo "   HALT  $paket nicht in $aus"
        exit 1
    end
    echo $zeile | uv pip compile - --no-deps $argv[5..-1] -o $ZIEL/$ziel
    or exit 1
    kopf $ZIEL/$ziel $beschreibung
end

set -l OHNE_TORCH --torch-backend cpu --no-emit-package torch

sperre linux-paket.txt tools/paket/requirements-paket.txt $GRUND $LINUX $OHNE_TORCH
sperre linux-appimage.txt tools/paket/requirements-appimage.txt $GRUND $LINUX $OHNE_TORCH
sperre linux-onnx.txt tools/paket/requirements-onnx-export.txt $GRUND $LINUX $OHNE_TORCH
sperre windows.txt tools/paket/requirements-windows.txt $GRUND $WINDOWS $OHNE_TORCH
MACOSX_DEPLOYMENT_TARGET=14.0 sperre macos.txt tools/paket/requirements-macos.txt \
    $GRUND $MAC
MACOSX_DEPLOYMENT_TARGET=13.4 sperre macos-intel.txt \
    tools/paket/requirements-macos-intel-bau.txt $GRUND $MACINTEL
sperre pdf.txt requirements-pdf.txt $GRUND $LINUX --no-deps
sperre pdf-macos-intel.txt tools/paket/requirements-pdf-macos-intel.txt \
    $GRUND $MACINTEL --no-deps

# torch in genau der Fassung, die die Aufloesung gewaehlt hat; dafuer
# einmal MIT torch aufloesen, nur fuer die Zeile.
set -l TMP (mktemp -d)
uv pip compile $STAMM/tools/paket/requirements-paket.txt $GRUND $LINUX \
    --torch-backend cpu -o $TMP/linux.txt
and uv pip compile $STAMM/tools/paket/requirements-windows.txt $GRUND $WINDOWS \
    --torch-backend cpu -o $TMP/windows.txt
or exit 1
einzeln linux-torch.txt torch $TMP/linux.txt \
    "der torch-Zeile von tools/paket/requirements-paket.txt" \
    $GRUND $LINUX --torch-backend cpu
einzeln windows-torch.txt torch $TMP/windows.txt \
    "der torch-Zeile von tools/paket/requirements-windows.txt" \
    $GRUND $WINDOWS --torch-backend cpu
rm -rf $TMP
MACOSX_DEPLOYMENT_TARGET=13.4 einzeln macos-intel-numpy.txt numpy \
    $ZIEL/macos-intel.txt "der numpy-Zeile von sperre/macos-intel.txt" \
    $GRUND $MACINTEL

for f in linux-torch.txt windows-torch.txt
    if not string match -q '*+cpu*' -- (string match -r '^torch==\S+' <$ZIEL/$f)
        echo "   HALT  torch ohne +cpu in $f"
        exit 1
    end
end

for f in $ZIEL/*.txt
    printf '   %-22s %3d Pakete\n' (basename $f) (string match -r '^[a-z0-9]' <$f | count)
end
