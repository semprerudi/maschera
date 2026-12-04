#!/usr/bin/env fish
# Das Docker-Abbild bauen und die Fassung fuer `compose` hinterlegen.
#
#     fish tools/paket/bauen.fish
#
# ⚠️ Warum ein Skript und nicht ein `docker build` von Hand: die Marke
# muss zur Nummer in `app/serve.py` passen, und `compose.yaml` muss
# dieselbe Marke finden. Von Hand sind das zwei Stellen, die auseinander
# laufen — und ein Container, der still ein altes Abbild faehrt, ist
# genau die Sorte Fehler, die niemand sieht.

set -l STAMM (realpath (dirname (status filename))/../..)
cd $STAMM
or exit 1

set -l FASSUNG (fish $STAMM/tools/paket/fassung.fish)
or exit 1

echo "MASCHERA $FASSUNG"
# `--holen` (seit 2.1.1): das Abbild nicht bauen, sondern das fertige,
# signierte von GHCR ziehen, das `release.yml` beim Tag gebaut hat. Dann
# laeuft auf dem Server genau das, was auch alle anderen bekommen.
if contains -- --holen $argv
    if contains -- --test $argv
        echo "HALT: --holen und --test zusammen. Testfassungen liegen nie auf GHCR."
        exit 1
    end
    docker pull ghcr.io/semprerudi/maschera:$FASSUNG
    and docker tag ghcr.io/semprerudi/maschera:$FASSUNG maschera:$FASSUNG
    or exit 1
else
    # `--pull`: das Grundbild `python:3.13-slim` jedes Mal frisch holen. Ohne
    # bleibt der Bau beim Python, das zufaellig schon auf dem Server liegt —
    # und eine behobene Luecke der Standardbibliothek (z. B. `zipfile` in
    # 3.13.16) kaeme nie im Abbild an. Seit 2.6.0 steht im Dockerfile ein
    # fester Digest: neu wird das Grundbild dann, wenn Dependabot ihn hebt.
    docker build --pull -f tools/paket/Dockerfile -t maschera:$FASSUNG .
    or exit 1
end

# `docker compose` liest `.env` aus dem Verzeichnis der Compose-Datei.
# Deshalb liegt sie in `tools/paket/` und nicht im Projektstamm.
#
# ERGAENZEN, NICHT UEBERSCHREIBEN (`>>`, nicht `>`): in der `.env` stehen
# die Werte des Betreibers. Ein Werkzeug, das sie zerstoert und dabei
# «geschrieben» meldet, ist schlimmer als eines, das abbricht.
set -l ENVDATEI $STAMM/tools/paket/.env
set -l rest
if test -f $ENVDATEI
    # Alle Zeilen ausser der Fassung behalten, in ihrer Reihenfolge.
    set rest (grep -v '^MASCHERA_FASSUNG=' $ENVDATEI)
end
printf '%s\n' $rest "MASCHERA_FASSUNG=$FASSUNG" > $ENVDATEI.neu
and mv $ENVDATEI.neu $ENVDATEI
or exit 1
echo "gesetzt in tools/paket/.env:  MASCHERA_FASSUNG=$FASSUNG"
if test (count $rest) -gt 0
    echo "  "(count $rest)" weitere Zeile(n) unveraendert erhalten"
end

# ⚠️ EIN TESTBAU BEKOMMT KEINEN GHCR-NAMEN (`--test`, seit 18.10.2026).
# Sonst truege das Abbild der Teststufe lokal `ghcr…:latest`, und das
# naechste `docker push …:latest` veroeffentlichte einen Testbau.
if contains -- --test $argv
    docker images maschera:$FASSUNG --format '  {{.Repository}}:{{.Tag}}  {{.Size}}'
    echo "  Testbau — ohne GHCR-Namen"
    exit 0
end

# Derselbe Bau unter dem Namen, unter dem er auf GitHub liegt. Nur ein
# zweiter Name, kein zweites Abbild — hochgeladen wird er erst auf
# ausdrueckliches «Los» (`docker push`, von Hand).
set -l GHCR ghcr.io/semprerudi/maschera
docker tag maschera:$FASSUNG $GHCR:$FASSUNG
and docker tag maschera:$FASSUNG $GHCR:latest
or exit 1

docker images maschera:$FASSUNG --format '  {{.Repository}}:{{.Tag}}  {{.Size}}'
echo "  auch als $GHCR:$FASSUNG und :latest"
