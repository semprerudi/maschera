"""Die Oberflaeche in einem echten Browser (seit 2.7.0, Gesamtanalyse G17).

`test_oberflaeche.js` prueft die Logik gegen eine Attrappe des DOM und das
CSS als Text. Was nur ein Browser zeigt, fiel dort durch: ein Element mit
`hidden`, das eine `display`-Regel doch zeigt (dreimal passiert), fehlende
Fokusrahmen, ein Dialog, aus dem die Tabulatortaste entweicht (G9). Hier
laeuft die echte Seite in Chromium (Playwright), bedient wie von Hand.

Der Dienst startet mit `--ohne-modell` in einem leeren Konfigurationsordner:
geprueft wird die Oberflaeche, nicht die Erkennung, und nichts vom
Anwender wird gelesen. Ohne Playwright oder Chromium meldet sich die
Pruefung als uebersprungen (in der CI fehlen sie).

    python3 tests/test_browser.py
"""
from __future__ import annotations

import re
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tests"))

try:
    from playwright.sync_api import Error as PwFehler
    from playwright.sync_api import sync_playwright
except ImportError:
    print("UEBERSPRUNGEN: Playwright nicht installiert (requirements-dev.txt).")
    raise SystemExit(0)

from browser_dienst import dienst_starten

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


def bereit(seite) -> None:
    """Warten, bis die Tags geladen sind und der Willkommensschirm steht."""
    seite.wait_for_function("() => typeof z !== 'undefined' && Object.keys(z.tags).length > 0",
                            timeout=30000)
    # Der Willkommensschirm kommt erst nach `fensterBereit()` (rund 700 ms);
    # wer vorher schliesst, wird von ihm wieder ueberdeckt. Der Ordner ist
    # leer, also erscheint er sicher.
    seite.wait_for_selector("#willkommen:not([hidden])", timeout=30000)


def willkommen_zu(seite) -> None:
    seite.evaluate("() => willkommenSchliessen(false)")
    seite.wait_for_selector("#willkommen", state="hidden")


# Wie breit die Seite wirklich ist. ⚠️ Bei MASCHERA rollt `body` selbst
# (`overflow-x: auto`), nicht das Dokument: `documentElement.scrollWidth`
# allein bleibt bei der Fensterbreite, auch wenn darin etwas uebersteht
# (Gegenprobe 3.12.2026: body mit 600 px fiel so nicht auf).
#
# ⚠️ Und NICHT gegen `innerWidth`: in der Handy-Emulation waechst die
# Layoutbreite mit dem Inhalt (wie ein Telefon, das herauszoomt), und
# `innerWidth` meldete dann 600 statt 375. Verglichen wird mit der
# eingestellten Fensterbreite.
BREITE = """() => Math.max(document.documentElement.scrollWidth,
                         document.body.scrollWidth)"""


def zu_breit(seite) -> str | None:
    """Grund, wenn die Seite breiter ist als das eingestellte Fenster."""
    soll = seite.viewport_size["width"]
    ist = seite.evaluate(BREITE)
    return None if ist <= soll + 1 else f"Seite ist {ist} px breit bei {soll} px Fenster"


def versteckt_aber_sichtbar(seite) -> list[str]:
    """Elemente mit `hidden`, die trotzdem Platz einnehmen."""
    return seite.evaluate("""() => [...document.querySelectorAll('[hidden]')]
        .filter(e => getComputedStyle(e).display !== 'none')
        .map(e => e.id || e.className || e.tagName)""")


with tempfile.TemporaryDirectory() as konf:
    dienst, adresse = dienst_starten(konf)
    try:
        with sync_playwright() as pw:
            try:
                browser = pw.chromium.launch()
            except PwFehler as e:
                print(f"UEBERSPRUNGEN: Chromium fehlt ({str(e).splitlines()[0]}); "
                      "einmal: python3 -m playwright install chromium")
                raise SystemExit(0) from None
            seite = browser.new_page(viewport={"width": 1400, "height": 900})
            konsole: list[str] = []
            seite.on("console", lambda m: konsole.append(m.text)
                     if m.type in ("error", "warning") else None)
            seite.on("pageerror", lambda e: konsole.append(f"pageerror: {e}"))

            print("1. Die Seite laedt ohne Fehler, alle Teile sind da")
            seite.goto(adresse)
            bereit(seite)
            teile = seite.evaluate(
                "() => [...document.scripts].map(s => s.getAttribute('src'))")
            check(len(teile) >= 10, f"nur {len(teile)} Skripte geladen: {teile}")
            check(not konsole, f"Konsole meldet: {konsole[:3]}")
            if not failures:
                print(f"   OK   {len(teile)} Skripte, Konsole leer")

            print("\n2. Was `hidden` traegt, ist wirklich unsichtbar")
            # Die Regel aus CLAUDE.md: `hidden` verliert gegen `display`.
            # Gemessen in drei Zustaenden: Start, Dialog offen, Dialog zu.
            vor = len(failures)
            check(not versteckt_aber_sichtbar(seite),
                  f"beim Start sichtbar trotz hidden: {versteckt_aber_sichtbar(seite)}")
            willkommen_zu(seite)
            seite.click("#knopf-einstellungen")
            seite.wait_for_selector("#einst:not([hidden])")
            check(not versteckt_aber_sichtbar(seite),
                  f"im Einstellungsdialog sichtbar trotz hidden: {versteckt_aber_sichtbar(seite)}")
            if len(failures) == vor:
                print("   OK   in Start und Einstellungsdialog")

            print("\n3. Die Tabulatortaste bleibt im offenen Dialog (G9)")
            vor = len(failures)
            draussen = []
            for _ in range(60):
                seite.keyboard.press("Tab")
                if not seite.evaluate(
                        "() => document.getElementById('einst').contains(document.activeElement)"):
                    draussen.append(seite.evaluate(
                        "() => document.activeElement.id || document.activeElement.tagName"))
            check(not draussen, f"Fokus verliess den Dialog: {draussen[:3]}")
            for _ in range(10):
                seite.keyboard.press("Shift+Tab")
            check(seite.evaluate(
                "() => document.getElementById('einst').contains(document.activeElement)"),
                "mit Shift+Tab verliess der Fokus den Dialog")
            if len(failures) == vor:
                print("   OK   60 Mal Tab und 10 Mal Shift+Tab, immer im Dialog")

            print("\n4. Mit der Tastatur traegt der fokussierte Knopf einen Rahmen")
            vor = len(failures)
            rahmen = seite.evaluate("""() => {
                const e = document.activeElement, s = getComputedStyle(e);
                return {id: e.id || e.tagName, stil: s.outlineStyle,
                        breite: parseFloat(s.outlineWidth), schatten: s.boxShadow};
            }""")
            check(rahmen["stil"] != "none" and rahmen["breite"] > 0
                  or rahmen["schatten"] not in ("none", ""),
                  f"kein sichtbarer Fokusrahmen an {rahmen}")
            seite.click("#knopf-einst-abbrechen")
            seite.wait_for_selector("#einst", state="hidden")
            check(not versteckt_aber_sichtbar(seite),
                  f"nach dem Schliessen sichtbar trotz hidden: {versteckt_aber_sichtbar(seite)}")
            if len(failures) == vor:
                print(f"   OK   Rahmen an {rahmen['id']}, Dialog schliesst sauber")

            print("\n5. Beispiel maskieren, auch ohne Modell bleibt keine Pruefziffer offen")
            vor = len(failures)
            seite.click("#knopf-beispiel")
            seite.click("#knopf-maskieren")
            seite.wait_for_function("() => z.antwort && z.antwort.spans", timeout=60000)
            maskiert = seite.evaluate("() => z.antwort.maskiert || ''")
            check("[AHVN13_" in maskiert or "[IBAN_" in maskiert,
                  f"keine Pruefsummen-Platzhalter im Ergebnis: {maskiert[:200]!r}")
            check(re.search(r"756[.\s]?\d{4}", maskiert) is None,
                  "eine AHV-Nummer steht im Klartext")
            check(not konsole, f"Konsole nach dem Maskieren: {konsole[:3]}")
            if len(failures) == vor:
                print("   OK   Platzhalter da, Konsole leer")

            print("\n6. Auf dem Handy rollt nichts seitwaerts")
            vor = len(failures)
            handy = browser.new_page(viewport={"width": 375, "height": 812},
                                     is_mobile=True, has_touch=True)
            handy.goto(adresse)
            bereit(handy)
            for zustand in ("Willkommen", "Arbeitsfläche"):
                if zustand == "Arbeitsfläche":
                    willkommen_zu(handy)
                grund = zu_breit(handy)
                check(grund is None, f"{zustand}: {grund}")

            check(not versteckt_aber_sichtbar(handy),
                  f"auf dem Handy sichtbar trotz hidden: {versteckt_aber_sichtbar(handy)}")
            if len(failures) == vor:
                print("   OK   375 px ohne seitliches Rollen")

            print("\n7. Vier Sprachen und dunkel: nichts rollt seitwaerts, nichts Verstecktes zeigt sich")
            # Franzoesisch und Italienisch sind oft laenger als Deutsch; eine
            # Beschriftung, die nur deutsch passt, schiebt die Seite breit.
            vor = len(failures)
            dunkel = browser.new_page(viewport={"width": 375, "height": 812},
                                      is_mobile=True, has_touch=True,
                                      color_scheme="dark")
            dunkel.goto(adresse)
            bereit(dunkel)
            willkommen_zu(dunkel)
            for sprache in ("de", "fr", "it", "en"):
                dunkel.evaluate(f"() => spracheWaehlen('{sprache}')")
                dunkel.wait_for_function(f"() => z.sprache === '{sprache}'")
                dunkel.wait_for_timeout(200)
                grund = zu_breit(dunkel)
                check(grund is None, f"{sprache}, dunkel: {grund}")
                check(not versteckt_aber_sichtbar(dunkel),
                      f"{sprache}, dunkel: sichtbar trotz hidden: {versteckt_aber_sichtbar(dunkel)}")
            hell = dunkel.evaluate("() => getComputedStyle(document.body).backgroundColor")
            check(hell not in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"),
                  f"dunkel gewuenscht, Hintergrund ist {hell}")
            check(not konsole, f"Konsole nach dem Sprachwechsel: {konsole[:3]}")
            if len(failures) == vor:
                print("   OK   de, fr, it, en dunkel auf 375 px")

            print("\n8. Lage am Bildschirm: Einpflegen rechts, Sendehinweis ganz lesbar")
            # Bisher nur am CSS-Text geprueft (test_oberflaeche.js 34 und 50).
            # Hier die Wirkung: der Knopf steht am linken Rand seines Fusses,
            # und «Verlaesst dein Geraet» ist sichtbar und nicht abgeschnitten,
            # breit wie auf dem Handy, in allen vier Sprachen.
            vor = len(failures)
            # 03 bis 05 stehen seit 3.0.0-test.37 in der Ansicht «Mit KI
            # weiterarbeiten».
            for s_ in (seite, handy):
                s_.evaluate("() => ansichtWaehlen('ki')")
                s_.wait_for_timeout(200)
            lage = seite.evaluate("""() => {
                const k = document.getElementById('knopf-einpflegen04');
                const f = k.parentElement, kr = k.getBoundingClientRect(),
                      fr = f.getBoundingClientRect(), fs = getComputedStyle(f);
                // Seit 18.12.2026 rechts, wie die Hauptknoepfe der anderen
                // Fuesse; «Leeren» steht links.
                return {abstand: fr.right - kr.right - parseFloat(fs.paddingRight)
                                 - parseFloat(fs.borderRightWidth),
                        breite: kr.width};
            }""")
            check(lage["breite"] > 0 and abs(lage["abstand"]) <= 2,
                  f"«Vokabular einpflegen» steht nicht rechts: {lage}")
            # Zeichen und Wort: 8 px, nicht Zwischenraum UND Rand (Meldung
            # 18.12.2026, «Neu» und «In Prompt» hatten 14 und 16). Gemessen
            # an jedem Knopf mit Zeichen und Wort, breit und schmal.
            # Ausnahmen mit Absicht schmal: «Beispiel» in der Ablage und
            # «Neu» unter 01 (ausgeblendet).
            for s_ in (seite, handy):
                weit = s_.evaluate("""() => {
                    const px = (v) => parseFloat(v) || 0, aus = [];
                    for (const b of document.querySelectorAll('button.tat, a.tat')) {
                        if (['knopf-beispiel', 'knopf-neu'].includes(b.id)) continue;
                        const cs = getComputedStyle(b);
                        // Was nicht dasteht, hat keinen Abstand (breit der
                        // Splitknopf, seit 3.0.0-test.54 durch zwei ersetzt).
                        if (cs.display === 'none') continue;
                        const k = [...b.children].filter((c) =>
                            ['svg', 'span'].includes(c.tagName.toLowerCase())
                            && getComputedStyle(c).display !== 'none');
                        const svg = k.find((c) => c.tagName.toLowerCase() === 'svg');
                        const sp = k.find((c) => c.tagName === 'SPAN');
                        if (!svg || !sp) continue;
                        const gap = /flex|grid/.test(cs.display) ? px(cs.columnGap) : 0;
                        const vorn = k.indexOf(svg) < k.indexOf(sp);
                        const a = gap + (vorn
                            ? px(getComputedStyle(svg).marginRight) + px(getComputedStyle(sp).marginLeft)
                            : px(getComputedStyle(sp).marginRight) + px(getComputedStyle(svg).marginLeft));
                        if (Math.abs(a - 8) > 0.5) aus.push((b.id || b.className) + ': ' + a);
                    }
                    return aus;
                }""")
                check(not weit, f"Zeichen und Wort nicht 8 px auseinander: {weit}")
            hinweis = """() => {
                const t = document.getElementById('onlinewarnung-text');
                const r = t.getBoundingClientRect();
                return {text: t.textContent.trim(), breite: r.width,
                        sichtbar: getComputedStyle(t).display !== 'none'
                                  && getComputedStyle(t).visibility !== 'hidden',
                        abgeschnitten: t.scrollWidth > t.clientWidth + 1};
            }"""
            for name, s_ in (("breit", seite), ("Handy", handy)):
                for sprache in ("de", "fr", "it", "en"):
                    s_.evaluate(f"() => spracheWaehlen('{sprache}')")
                    s_.wait_for_function(f"() => z.sprache === '{sprache}'")
                    h = s_.evaluate(hinweis)
                    check(h["sichtbar"] and h["breite"] > 0 and h["text"]
                          and not h["abgeschnitten"],
                          f"{name}, {sprache}: Sendehinweis nicht ganz lesbar: {h}")
            if len(failures) == vor:
                print("   OK   Einpflegen rechts, Sendehinweis in vier Sprachen ganz lesbar")
            browser.close()
    finally:
        dienst.send_signal(signal.SIGINT)
        try:
            dienst.wait(timeout=10)
        except subprocess.TimeoutExpired:
            dienst.kill()

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Oberflaeche im Browser in Ordnung.")
