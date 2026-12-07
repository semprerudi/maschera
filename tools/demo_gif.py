#!/usr/bin/env python3
"""Ein kurzes Demo-GIF fuer das README: Beispiel, Maskieren, Antwort, Ruecktausch.

    python3 tools/demo_gif.py                 # de und en nach docs/bilder/
    python3 tools/demo_gif.py --sprachen en

Derselbe Aufbau wie `tools/schirmbilder.py`: LEERE Konfiguration
(`XDG_CONFIG_HOME` zeigt in einen temporaeren Ordner), das erfundene Beispiel
der App, die erfundene Vorlage und Antwort von dort. Kein Name, keine Regel
und kein Dienst des Entwicklers kommt ins Bild.

Playwright nimmt ein Video auf, ffmpeg macht daraus ein GIF mit eigener
Palette. Ergebnis: `docs/bilder/demo-<sprache>.gif`, etwa 960 Pixel breit.
Braucht Playwright mit Chromium, ffmpeg und das Modell.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))

import schirmbilder as sb  # noqa: E402

FENSTER = {"width": 1440, "height": 850}
BREITE_GIF = 960
BILDER_JE_SEKUNDE = 5


def pause(seite, ms: int) -> None:
    seite.wait_for_timeout(ms)


def vorfuehren(seite, sprache: str) -> None:
    """Der Ablauf, mit Pausen, damit man ihm folgen kann."""
    sb.sprache_waehlen(seite, sprache)
    seite.wait_for_selector("#knopf-beispiel:not([disabled])")
    pause(seite, 1200)
    seite.click("#knopf-beispiel")
    pause(seite, 1800)
    seite.click("#knopf-maskieren")
    seite.wait_for_selector("#knopf-uebernahme:not([disabled])",
                            timeout=180_000)
    seite.wait_for_selector("#legende > *", state="attached")
    pause(seite, 3000)
    seite.click("#knopf-uebernahme")
    seite.wait_for_selector("#prompt", state="visible")
    pause(seite, 800)
    seite.click("#knopf-vorlagen")
    pause(seite, 700)
    seite.locator("#vorlagen-liste button.waehlen").first.click()
    seite.wait_for_selector("#knopf-senden:not([disabled])")
    pause(seite, 1800)
    seite.fill("#antwort04", sb.ANTWORT[sprache])
    seite.wait_for_selector("#knopf-einpflegen04:not([disabled])")
    pause(seite, 1500)
    seite.click("#knopf-einpflegen04")
    seite.wait_for_selector("#knopf-final-kopieren:not([disabled])",
                            timeout=60_000)
    seite.wait_for_selector(".blitz", state="detached")
    seite.mouse.move(5, 5)
    pause(seite, 3500)


def zu_gif(video: Path, ziel: Path) -> None:
    filter_ = (f"fps={BILDER_JE_SEKUNDE},scale={BREITE_GIF}:-1:flags=lanczos,"
               "split[a][b];[a]palettegen=stats_mode=diff[p];"
               "[b][p]paletteuse=dither=none:diff_mode=rectangle")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video),
                    "-vf", filter_, "-loop", "0", str(ziel)], check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", default="runs/ch-v71f")
    ap.add_argument("--port", type=int, default=4198)
    ap.add_argument("--sprachen", default="de,en")
    ap.add_argument("--nach", default=str(WURZEL / "docs" / "bilder"))
    args = ap.parse_args()
    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg fehlt.")
    from playwright.sync_api import sync_playwright

    adresse = f"http://127.0.0.1:{args.port}"
    ziel = Path(args.nach)
    ziel.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as leer, \
            tempfile.TemporaryDirectory() as filme:
        umgebung = {**os.environ, "XDG_CONFIG_HOME": leer,
                    "PYTHONUNBUFFERED": "1"}
        dienst = subprocess.Popen(
            [sys.executable, str(WURZEL / "app" / "oberflaeche.py"),
             "--model", args.model, "--host", "127.0.0.1",
             "--port", str(args.port)],
            cwd=WURZEL, env=umgebung,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            sb.warten_auf_dienst(adresse)
            sb.dienste_setzen(adresse)
            with sync_playwright() as pw:
                browser = pw.chromium.launch()
                for sprache in [s for s in args.sprachen.split(",") if s]:
                    sb.vorlage_setzen(adresse, sprache)
                    # Ein Durchgang ohne Aufnahme waermt das Modell an, sonst
                    # steht das GIF beim ersten Maskieren sekundenlang still.
                    warm = sb.kontext_neu(browser, viewport=FENSTER)
                    w = warm.new_page()
                    w.goto(adresse)
                    sb.ablauf(w, sprache, "maskiert")
                    warm.close()
                    ordner = Path(filme) / sprache
                    kontext = sb.kontext_neu(
                        browser, viewport=FENSTER, color_scheme="light",
                        record_video_dir=str(ordner), record_video_size=FENSTER)
                    seite = kontext.new_page()
                    seite.goto(adresse)
                    vorfuehren(seite, sprache)
                    video = Path(seite.video.path())
                    kontext.close()
                    gif = ziel / f"demo-{sprache}.gif"
                    zu_gif(video, gif)
                    print(f"   {gif.name}: {gif.stat().st_size // 1024} KB")
                browser.close()
        finally:
            dienst.terminate()
            dienst.wait(timeout=30)
    return 0


if __name__ == "__main__":
    sys.exit(main())
