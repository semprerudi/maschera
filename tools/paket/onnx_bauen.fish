#!/usr/bin/env fish
# Das Modell als ONNX FP32 fuer ein Paket, das ohne torch rechnet (seit 2.10.0, S12).
#
#     fish tools/paket/onnx_bauen.fish <ziel>
#
# In einer eigenen, wegwerfbaren Umgebung nur aus den Sperrlisten: torch
# einzeln vom CPU-Index (`sperre/linux-torch.txt`), alles andere aus
# `sperre/linux-onnx.txt`, jedes Rad mit Pruefsumme. Dieselben Schritte wie
# der Job `onnx-export` in `.github/workflows/pakete.yml`:
#
#   1. Gewichte gegen das Manifest pruefen (`packs/ch/modell.json`).
#   2. Export mit `tools/build_release.py` (FP32, ohne Kuerzen), der die
#      Pruefsummen schreibt, ohne die `app/serve.py` nicht startet.
#   3. `tools/onnx_vergleich.py --streng`: kippt eine Wahrscheinlichkeit an
#      einer Schwelle, bricht der Bau ab.
#
# Das Paket selbst traegt danach weder torch noch transformers.

set -l STAMM (realpath (dirname (status filename))/../..)
cd $STAMM
or exit 1

if test (count $argv) -ne 1
    echo "Aufruf: fish tools/paket/onnx_bauen.fish <ziel>"
    exit 2
end
set -l ZIEL $argv[1]
set -l MODELL runs/ch-v83

if not test -f $MODELL/model.safetensors
    echo "ABBRUCH: $MODELL/model.safetensors fehlt."
    exit 1
end

set -l UMG (mktemp -d)
function aufraeumen --on-event fish_exit --inherit-variable UMG
    rm -rf $UMG
end

echo "── ONNX 1. Umgebung nur aus den Sperrlisten"
uv venv --quiet --seed --python 3.13 $UMG/venv
or exit 1
set -l PY $UMG/venv/bin/python
$PY -m pip download --quiet --no-cache-dir --no-deps --require-hashes \
    --index-url https://download.pytorch.org/whl/cpu \
    -r tools/paket/sperre/linux-torch.txt -d $UMG/rad
or exit 1
$PY -m pip install --quiet --no-cache-dir --no-deps --no-index $UMG/rad/torch-*.whl
and $PY -m pip install --quiet --no-cache-dir --require-hashes --no-deps \
    -r tools/paket/sperre/linux-onnx.txt
and $PY -m pip install --quiet --no-cache-dir --require-hashes --no-deps \
    -r tools/paket/sperre/pdf.txt
or exit 1
set -l torchfassung ($PY -c "import torch; print(torch.__version__)")
if not string match -q "*+cpu*" -- "$torchfassung"
    echo "   HALT  torch ist '$torchfassung' — ohne '+cpu'."
    exit 1
end
echo "   ok    torch $torchfassung"

echo "── ONNX 2. Gewichte gegen das Manifest"
$PY -c "
import sys
from pathlib import Path
from core import modell
s = modell.pruefe(Path('$MODELL'), modell.manifest('ch'))
print('   ' + ('; '.join(s) if s else 'ok    Gewichte wie im Manifest'))
sys.exit(1 if s else 0)
"
or exit 1

echo "── ONNX 3. Export FP32"
rm -rf $ZIEL
$PY tools/build_release.py --checkpoint $MODELL --out $ZIEL --no-trim --no-quantize --tabelle-halb
or exit 1

echo "── ONNX 4. Streng gegen torch"
$PY tools/onnx_vergleich.py --torch $MODELL --onnx $ZIEL --streng
or exit 1
echo "   ok    $ZIEL"
