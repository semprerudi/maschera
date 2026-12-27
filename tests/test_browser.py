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

import io
import re
import signal
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(WURZEL / "tests"), str(WURZEL)]

try:
    from playwright.sync_api import Error as PwFehler
    from playwright.sync_api import sync_playwright
except ImportError:
    print("UEBERSPRUNGEN: Playwright nicht installiert (requirements-dev.txt).")
    raise SystemExit(0)

from browser_dienst import chromium, dienst_starten, mit_namen
from core.dokumente import lies_daten, ocr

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


def scan(seiten: int) -> bytes:
    """Ein erfundenes PDF aus lauter Bildern, jedes anders."""
    import pymupdf
    with pymupdf.open() as aus:
        for n in range(seiten):
            with pymupdf.open() as text:
                s = text.new_page()
                for z in range(40):
                    s.insert_text((60, 60 + z * 18), f"Seite {n} Zeile {z}: der Termin steht fest, {n * z}", fontsize=11)
                bild = s.get_pixmap(dpi=200).tobytes("jpeg")
            aus.new_page().insert_image(pymupdf.paper_rect("a4"), stream=bild)
        roh: bytes = aus.tobytes()
    return roh


def willkommen_zu(seite) -> None:
    # Die Anleitung geht eine Sekunde nach dem ersten Maskieren von selbst auf
    # und lag am 23.12.2026 auf GitHub ueber dem Knopf, den Punkt 12 klickt.
    # Die Marke, nicht `z.anleitungFaellig`: das setzt erst das Maskieren.
    seite.evaluate("() => { willkommenSchliessen(false); markeSetzen('anleitung', true); }")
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
                browser = chromium(pw)
            except PwFehler as e:
                print(f"UEBERSPRUNGEN: Chromium fehlt ({str(e).splitlines()[0]}); "
                      "einmal: python3 -m playwright install chromium")
                raise SystemExit(0) from None
            seite = mit_namen(browser.new_page(viewport={"width": 1400, "height": 900}))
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

            print("\n4. Mit der Tastatur traegt jedes Element im Dialog einen Rahmen")
            vor = len(failures)
            # Jedes, nicht das zufaellig erreichte: die Adressfelder der Dienste
            # hatten keinen, und der Test traf sie nur, wenn sie frueh geladen waren.
            seite.wait_for_selector("#einst-dienste input")
            gesehen4 = set()
            for _ in range(60):
                seite.keyboard.press("Tab")
                rahmen = seite.evaluate("""() => {
                    const e = document.activeElement, s = getComputedStyle(e);
                    return {id: e.id || e.tagName + " " + e.className, stil: s.outlineStyle, in_dienst: !!e.closest("#einst-dienste") && e.tagName === "INPUT",
                            breite: parseFloat(s.outlineWidth), schatten: s.boxShadow};
                }""")
                gesehen4.add(rahmen["in_dienst"])
                check(rahmen["stil"] != "none" and rahmen["breite"] > 0 or rahmen["schatten"] not in ("none", ""),
                      f"kein sichtbarer Fokusrahmen an {rahmen}")
            check(True in gesehen4, "kein Adressfeld erreicht, die Probe prueft nichts")
            seite.click("#knopf-einst-abbrechen")
            seite.wait_for_selector("#einst", state="hidden")
            check(not versteckt_aber_sichtbar(seite),
                  f"nach dem Schliessen sichtbar trotz hidden: {versteckt_aber_sichtbar(seite)}")
            if len(failures) == vor:
                print("   OK   Rahmen an jedem Element, Dialog schliesst sauber")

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
            handy = mit_namen(browser.new_page(viewport={"width": 375, "height": 812},
                                     is_mobile=True, has_touch=True))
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
            dunkel = mit_namen(browser.new_page(viewport={"width": 375, "height": 812},
                                      is_mobile=True, has_touch=True,
                                      color_scheme="dark"))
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
                const k = document.getElementById('knopf-senden');
                return k.title || k.getAttribute('data-titel') || '';
            }"""
            for name, s_ in (("breit", seite), ("Handy", handy)):
                for sprache in ("de", "fr", "it", "en"):
                    s_.evaluate(f"() => spracheWaehlen('{sprache}')")
                    s_.wait_for_function(f"() => z.sprache === '{sprache}'")
                    h = s_.evaluate(hinweis)
                    wort = s_.evaluate("() => t().zoneHinaus")
                    check(h.startswith(wort),
                          f"{name}, {sprache}: Sendeknopf ohne Hinweis im Tooltip: {h}")
            if len(failures) == vor:
                print("   OK   Einpflegen rechts, Sendehinweis in vier Sprachen im Tooltip")
            print("\n9. Erster Start in der Sprache des Geraets, Kopf lesbar, Punkte gross genug (seit 3.1.0)")
            vor = len(failures)
            lum = """(e) => {
                const k = document.createElement('canvas').getContext('2d');
                const rgb = (c) => { k.fillStyle = c; k.fillRect(0, 0, 1, 1);
                    return [...k.getImageData(0, 0, 1, 1).data].slice(0, 3); };
                const l = (c) => rgb(c).map((v) => v / 255).map((v) =>
                    v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)
                    .reduce((s, v, i) => s + v * [0.2126, 0.7152, 0.0722][i], 0);
                let g = e;
                while (g.parentElement && getComputedStyle(g).backgroundColor === 'rgba(0, 0, 0, 0)')
                    g = g.parentElement;
                const a = l(getComputedStyle(e).color), b = l(getComputedStyle(g).backgroundColor);
                return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
            }"""
            for gebiet, soll in (("fr-CH", "fr"), ("it-CH", "it"), ("en-GB", "en"),
                                 ("de-CH", "de"), ("pt-PT", "de")):
                welt = mit_namen(browser.new_context(locale=gebiet, viewport={"width": 1400, "height": 900}))
                s_ = welt.new_page()
                s_.route("**/api/einstellungen", lambda r: r.fulfill(json={
                    **r.fetch().json(), "eigene": False, "sprache": "de"}))
                s_.goto(adresse)
                bereit(s_)
                ist = s_.evaluate("() => z.sprache")
                check(ist == soll, f"{gebiet}: die Oberflaeche beginnt in «{ist}»")
                if soll == "fr":
                    for wahl in (".sprachgruppe button:not([aria-pressed=true])", ".vokabular-leer"):
                        for e in s_.locator(wahl).all():
                            if e.is_visible():
                                k = e.evaluate(lum)
                                check(k >= 4.5, f"{wahl}: Kontrast {k:.2f} unter 4.5")
                    s_.evaluate("() => willkommenZeigen()")
                    masse = s_.evaluate("""() => [...document.querySelectorAll('.willkommen-punkte .punkt')]
                        .map((p) => { const r = p.getBoundingClientRect(),
                            i = parseFloat(getComputedStyle(p, '::after').top) || 0;
                            return r.width - 2 * i; })""")
                    check(masse and min(masse) >= 24, f"Punkte im Willkommen zu klein: {masse}")
                welt.close()
            if len(failures) == vor:
                print("   OK   vier Sprachen, Portugiesisch faellt auf Deutsch, Kontrast ab 4.5")
            print("\n10. Nach dem Neuladen gilt, was gespeichert ist (seit 3.1.0)")
            # Beide Fehler sah nur der ganze Weg: speichern, neu laden, ansehen.
            vor = len(failures)
            welt = mit_namen(browser.new_context(locale="fr-CH", viewport={"width": 1400, "height": 900}))
            s_ = welt.new_page()
            gemerkt: dict = {}

            def einst(weg) -> None:
                # Ein frischer Anwender: bis zum ersten Speichern `eigene: false`.
                if weg.request.method == "PUT":
                    gemerkt.update(weg.request.post_data_json, eigene=True)
                    weg.fulfill(json=gemerkt)
                    return
                weg.fulfill(json=gemerkt or {**weg.fetch().json(), "eigene": False, "sprache": "de"})
            s_.route("**/api/einstellungen", einst)
            s_.goto(adresse)
            bereit(s_)
            check(s_.evaluate("() => z.sprache") == "fr", "der erste Start folgt nicht dem Geraet")
            s_.locator("#willkommen-sprachen button", has_text="DE").click()
            s_.wait_for_function("() => z.sprache === 'de'")
            s_.wait_for_timeout(400)
            s_.evaluate("""() => fetch('/api/vorlieben', {method: 'PUT',
                headers: {'Content-Type': 'application/json'}, body: JSON.stringify({klartext: ['ORG']})})""")
            s_.reload()
            bereit(s_)
            check(s_.evaluate("() => z.sprache") == "de", "die gewaehlte Sprache ist nach dem Neuladen weg")
            # Vor dem ersten Lauf: danach sagt es der Server (`antwort.ohne`).
            check("ORG" in s_.evaluate("() => z.klartext || []"),
                  "die lesbaren Typen sind nach dem Neuladen nicht geladen")
            willkommen_zu(s_)
            s_.click("#knopf-beispiel")
            # Ctrl+Enter im Textfeld maskiert.
            s_.focus("#orig")
            s_.keyboard.press("Control+Enter")
            s_.wait_for_function("() => z.antwort && z.antwort.spans", timeout=60000)
            s_.evaluate("() => { document.getElementById('knopf-uebernahme').click(); ansichtWaehlen('ki'); }")
            check("ORG" in s_.inner_text("#senden-klartext"),
                  "nach dem Neuladen fehlt, dass Firmen lesbar bleiben")
            s_.evaluate("""() => fetch('/api/vorlieben', {method: 'PUT',
                headers: {'Content-Type': 'application/json'}, body: JSON.stringify({klartext: []})})""")
            welt.close()
            if len(failures) == vor:
                print("   OK   Sprache und lesbare Typen halten, Ctrl+Enter maskiert")

            print("\n11. Zwei Anwender zugleich, einer bricht ab (seit 3.1.0)")
            vor = len(failures)
            a, b = (mit_namen(browser.new_page(viewport={"width": 1400, "height": 900})) for _ in range(2))
            fragen: dict[str, set] = {"a": set(), "b": set()}
            for name, s_ in (("a", a), ("b", b)):
                s_.on("request", lambda q, n=name: fragen[n].add(q.url.split("lauf=")[-1])
                      if "/api/fortschritt" in q.url else None)
                s_.goto(adresse)
                bereit(s_)
                willkommen_zu(s_)
            # Ein Scan mit vielen Seiten braucht Sekunden, der kurze Text nicht.
            with tempfile.NamedTemporaryFile(suffix=".pdf") as datei:
                datei.write(scan(12))
                datei.flush()
                a.set_input_files("#datei", datei.name)
                a.wait_for_function("() => z.laeuft", timeout=10000)
                b.click("#knopf-beispiel")
                b.click("#knopf-maskieren")
                b.wait_for_function("() => z.antwort && z.antwort.spans", timeout=60000)
                kennung = a.evaluate("() => z.laufKennung")
                stand = "(k) => fetch('/api/fortschritt?lauf=' + k).then((r) => r.json())"
                for _ in range(100):        # der Leseprozess braucht einen Moment
                    if a.evaluate(stand, kennung)["aktiv"]:
                        break
                    a.wait_for_timeout(100)
                check(a.evaluate(stand, kennung)["aktiv"], "der Scan war schon fertig, die Probe misst nichts")
                a.click("#knopf-warten-ab")
                a.wait_for_function("() => !z.laeuft", timeout=5000)
                for _ in range(30):
                    if not a.evaluate(stand, kennung)["aktiv"]:
                        break
                    a.wait_for_timeout(100)
                check(not a.evaluate(stand, kennung)["aktiv"], "der Server liest nach «Abbrechen» weiter")
            check(fragen["a"] and not (fragen["a"] & fragen["b"]), f"gemeinsame Kennungen: {fragen}")
            if len(failures) == vor:
                print("   OK   getrennte Staende, der abgebrochene Lauf endet auf dem Server")

            print("\n12. «Rückgängig» steht dort, wo entfernt wurde (seit 3.1.0)")
            # Auf dem Handy und im grossen Vokabular verdeckte der Reiter die
            # einzige Zeile (Gemini N7).
            vor = len(failures)
            for name, breite, oeffnen in (
                    ("breit", 1400, None), ("gross", 1400, "#bvok .gross-knopf"), ("Handy", 390, "#reiter-vok")):
                s_ = mit_namen(browser.new_page(viewport={"width": breite, "height": 844}))
                s_.goto(adresse)
                bereit(s_)
                willkommen_zu(s_)
                s_.evaluate("() => document.getElementById('knopf-beispiel').click()")
                s_.evaluate("() => document.getElementById('knopf-maskieren').click()")
                s_.wait_for_function("() => z.antwort && z.antwort.spans && !z.laeuft", timeout=60000)
                if oeffnen:
                    s_.click(oeffnen)
                anzahl = s_.evaluate("() => Object.keys(z.antwort.woerterbuch).length")
                s_.locator("#bvok .vok-weg").first.click()
                s_.wait_for_function("() => z.entfernt", timeout=5000)
                # Was obenauf liegt, nicht was `visible` heisst: im grossen
                # Vokabular liegt Bereich 02 sichtbar darunter.
                # Die Seite rollt weich dorthin; gezaehlt wird erst, wenn sie steht.
                s_.wait_for_function("""() => new Promise((r) => { const y = scrollY;
                    setTimeout(() => r(scrollY === y && [...document.querySelectorAll('[id^=knopf-rueckgaengig]')]
                      .some((k) => k.offsetParent && k.getBoundingClientRect().bottom <= innerHeight)), 150); })""", timeout=8000)
                oben = s_.evaluate("""() => [...document.querySelectorAll('[id^=knopf-rueckgaengig]')]
                    .filter((k) => { const r = k.getBoundingClientRect();
                      return r.width && k.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)); })
                    .map((k) => k.id)""")
                check(len(oben) == 1, f"{name}: erreichbar sind {oben}")
                if oben:
                    s_.click("#" + oben[0], timeout=3000)
                    check(s_.evaluate("() => Object.keys(z.antwort.woerterbuch).length") == anzahl,
                          f"{name}: der Eintrag kam nicht zurueck")
                s_.close()
            if len(failures) == vor:
                print("   OK   breit, vergroessert und auf dem Handy genau ein Knopf, und er wirkt")

            print("\n13. Handy: wischen, Tabelle ohne Worttrennung, Meldeformular, Video sofort abgewiesen (seit 3.5.0)")
            vor = len(failures)
            s_ = mit_namen(browser.new_page(viewport={"width": 432, "height": 760},
                                            is_mobile=True, has_touch=True))
            anfragen: list[str] = []
            s_.on("request", lambda q: anfragen.append(q.url))
            s_.goto(adresse)
            bereit(s_)
            willkommen_zu(s_)
            finger = s_.context.new_cdp_session(s_)

            def zug(von: tuple[int, int], bis: tuple[int, int]) -> None:
                """Ein Finger von hier nach dort, als echte Beruehrung."""
                finger.send("Input.dispatchTouchEvent", {
                    "type": "touchStart", "touchPoints": [{"x": von[0], "y": von[1]}]})
                for i in range(1, 6):
                    finger.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{
                        "x": von[0] + (bis[0] - von[0]) * i / 5,
                        "y": von[1] + (bis[1] - von[1]) * i / 5}]})
                finger.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})

            for oeffnen, feld, zu in (("willkommenZeigen(0)", "willkommenSeite", "willkommenSchliessen(false)"),
                                      ("anleitungZeigen(0)", "anleitungSeite", "anleitungSchliessen()")):
                s_.evaluate(f"() => {{ {oeffnen}; }}")
                kasten = s_.locator("#" + feld.replace("Seite", "-buehne")).bounding_box()
                y = int(kasten["y"] + 60)
                folge = []
                for von, bis in (((340, y), (90, y + 10)), ((340, y), (90, y)), ((90, y), (340, y)),
                                 ((340, y), (310, y)), ((200, y), (260, y + 150))):
                    zug(von, bis)
                    folge.append(s_.evaluate(f"() => z.{feld}"))
                # Links, links, rechts; ein kurzer und ein schraeger Zug blaettern nicht.
                check(folge == [1, 2, 1, 1, 1], f"{feld}: Seiten nach dem Wischen {folge}")
                s_.evaluate(f"() => {{ {zu}; }}")
            for sprache in ("de", "fr", "it", "en"):
                s_.evaluate("(l) => { z.sprache = l; }", sprache)
                s_.evaluate("() => willkommenZeigen(6)")
                koepfe = s_.evaluate("""() => {
                  const tab = document.querySelector(".willkommen-blatt.aktiv .willkommen-tabelle");
                  const f = tab.closest(".willkommen-bild");
                  return { breit: tab.scrollWidth > f.clientWidth, zeilen: [...tab.querySelectorAll("th")].map((th) => {
                    const n = th.firstChild, zeilen = [];
                    let oben = null;
                    for (let i = 0; i < n.length; i++) {
                      const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1);
                      const k = r.getClientRects()[0];
                      if (!k || n.data[i] === "\\n") continue;
                      if (oben === null || Math.abs(k.top - oben) > 3) { zeilen.push(""); oben = k.top; }
                      zeilen[zeilen.length - 1] += n.data[i];
                    }
                    return [n.data, zeilen];
                  }) };
                }""")
                check(not koepfe["breit"], f"{sprache}: die Tabelle ist breiter als ihr Feld")
                for text, zeilen in koepfe["zeilen"]:
                    # Jede Zeile besteht aus ganzen Woertern, die Zahl steht allein.
                    check(" ".join(z.strip() for z in zeilen).split() == text.split(),
                          f"{sprache}: getrenntes Wort in {zeilen}")
                    check("," not in text or zeilen[-1][0].isdigit(), f"{sprache}: Umbruch nicht nach dem Komma: {zeilen}")
                s_.evaluate("() => { willkommenSchliessen(false); testMeldungZeigen(); }")
                form = s_.evaluate("""() => {
                  const k = document.getElementById("knopf-meldung-senden").getBoundingClientRect();
                  const r = document.getElementById("seite-rumpf"), s = document.getElementById("seite");
                  return { unten: k.bottom, marke: !!r.querySelector(".marke"),
                    rollt: [r, s].some((e) => e.scrollHeight > e.clientHeight + 1 && getComputedStyle(e).overflowY !== "visible") };
                }""")
                check(form["unten"] <= 760 and not form["rollt"] and not form["marke"],
                      f"{sprache}: Meldeformular passt nicht auf den Schirm: {form}")
                s_.evaluate("() => seiteSchliessen()")
            s_.evaluate("() => { z.sprache = 'de'; }")
            for name, gross, erwartet in (("ferien.mp4", 1000, "Format .mp4"), ("riesig.pdf", 81 * 1024 * 1024, "grösser als 80 MB")):
                s_.evaluate("""([n, g]) => { document.getElementById("fehler").replaceChildren();
                  return ablegen(new File([new Uint8Array(g)], n)); }""", [name, gross])
                check(erwartet in s_.inner_text("#fehler"), f"{name}: Meldung {s_.inner_text('#fehler')!r}")
            check(not any("/api/lesen" in u for u in anfragen), "die Datei ging trotzdem an den Server")
            # Alte Formate nennt der Server, mit dem Ausweg.
            s_.evaluate("() => ablegen(new File([new Uint8Array(20)], 'alt.doc'))")
            check(any("/api/lesen" in u for u in anfragen) and ".docx" in s_.inner_text("#fehler"),
                  f"alt.doc: kein Ausweg genannt: {s_.inner_text('#fehler')!r}")
            s_.close()
            if len(failures) == vor:
                print("   OK   wischt in beiden Folgen, vier Sprachen ohne Trennung und ohne Rollen, Video ohne Hochladen")

            print("\n14. Handy: Passwortfrage fuer ein PDF, fett ist der ganze erste Satz (seit 3.5.0)")
            vor = len(failures)
            import pymupdf
            gesperrt = Path(konf) / "gesperrt.pdf"
            with pymupdf.open() as pdf:
                pdf.new_page().insert_text((60, 80), "Vertrag mit Renate Zumsteg")
                pdf.save(gesperrt, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="geheim", owner_pw="anders")
            s_ = mit_namen(browser.new_page(viewport={"width": 360, "height": 640}, is_mobile=True, has_touch=True))
            s_.goto(adresse)
            bereit(s_)
            willkommen_zu(s_)
            masse = """() => { const b = (q) => document.querySelector(q).getBoundingClientRect();
                const f = document.querySelector("#frage-text");
                return { fett: f.querySelector("strong").textContent, ganz: f.textContent,
                  loch: b(".frage-knoepfe").top - b("#frage-eingabe").bottom,
                  geheim: document.activeElement.id === "frage-eingabe" && document.activeElement.type === "password" }; }"""
            for sprache in ("de", "fr", "it", "en"):
                s_.evaluate("(l) => { z.sprache = l; z.orig = ''; document.getElementById('orig').value = ''; }", sprache)
                s_.set_input_files("#datei", str(gesperrt))
                for eintrag, schluessel in (("falsch", "passwortFrage"), ("geheim", "passwortFalsch")):
                    soll = s_.evaluate("(k) => t()[k]", schluessel)
                    s_.wait_for_function("(x) => !document.getElementById('frage').hidden"
                                         " && document.getElementById('frage-text').textContent === x", arg=soll, timeout=20000)
                    m = s_.evaluate(masse)
                    check(m["fett"] == soll.split("\n")[0] and "\n" in m["ganz"], f"{sprache}: fett ist nur {m['fett']!r}")
                    check(m["loch"] < 40, f"{sprache}: {m['loch']:.0f} px Leere unter dem Feld")
                    check(m["geheim"], f"{sprache}: kein Fokus im verdeckten Feld")
                    s_.keyboard.type(eintrag)
                    s_.keyboard.press("Enter")
                s_.wait_for_function("() => z.orig.includes('Zumsteg') && !z.laeuft", timeout=20000)
                check(s_.input_value("#frage-eingabe") == "", f"{sprache}: das Passwort bleibt im Feld liegen")
            s_.close()
            if len(failures) == vor:
                print("   OK   falsches und richtiges Passwort in vier Sprachen, nichts bleibt liegen")

            print("\n15. Mit der Tastatur in jeden Dialog und zurueck (seit 3.5.0)")
            # Hilfe, Impressum und Versionshinweise bekamen keinen Fokus, und
            # Escape schloss sie nicht: man kam nicht hinein und nicht hinaus.
            vor = len(failures)
            taste = mit_namen(browser.new_page(viewport={"width": 1400, "height": 900}))
            taste.goto(adresse)
            bereit(taste)
            willkommen_zu(taste)
            punkte = taste.evaluate("""() => { burgerAuf(true);
                const n = document.querySelectorAll('#burgermenu button:not(:disabled)').length;
                burgerAuf(false); return n; }""")
            check(punkte >= 5, f"nur {punkte} Punkte im Menue")
            drin = "() => !!document.activeElement.closest('[role=dialog]')"
            offen15 = """() => ['seite', 'einst', 'willkommen', 'anleitung', 'burgermenu']
                .filter((i) => !document.getElementById(i).hidden)"""
            for n in range(-1, punkte):
                knopf = "knopf-einstellungen" if n < 0 else "knopf-burger"
                taste.focus(f"#{knopf}")
                taste.keyboard.press("Enter")
                name = "Einstellungen"
                if n >= 0:
                    name = taste.evaluate("""(n) => { const b = document
                        .querySelectorAll('#burgermenu button:not(:disabled)')[n];
                        b.focus(); return b.textContent; }""", n)
                    taste.keyboard.press("Enter")
                taste.wait_for_timeout(250)
                check(taste.evaluate(drin), f"{name}: der Fokus steht nicht im Dialog")
                for _ in range(3):
                    taste.keyboard.press("Tab")
                check(taste.evaluate(drin), f"{name}: Tab verlaesst den Dialog")
                taste.keyboard.press("Escape")
                taste.wait_for_timeout(100)
                check(not taste.evaluate(offen15), f"{name}: nach Escape offen: {taste.evaluate(offen15)}")
                wo15 = taste.evaluate("() => document.activeElement.id")
                check(wo15 == knopf, f"{name}: der Fokus steht danach auf {wo15!r} statt {knopf}")
            taste.close()
            if len(failures) == vor:
                print(f"   OK   Einstellungen und {punkte} Punkte des Menues: hinein, Tab bleibt, Escape zurueck")

            print("\n16. Eine bearbeitete Datei kommt mit den echten Werten zurueck (seit 3.5.0)")
            vor = len(failures)
            for breite, hoehe in ((1400, 900), (390, 844)):
                for sprache in ("de", "fr", "it", "en"):
                    s_ = mit_namen(browser.new_page(viewport={"width": breite, "height": hoehe}))
                    s_.goto(adresse)
                    bereit(s_)
                    willkommen_zu(s_)
                    s_.evaluate("""(sp) => { spracheWaehlen(sp); ansichtWaehlen('ki');
                        z.antwort = { maskiert: '[CITY_1]', woerterbuch: { '[CITY_1]': 'Olten' },
                                      spans: [], kennzahlen: {} }; zeichne(); }""", sprache)
                    knopf = s_.locator("#knopf-datei-antwort")
                    knopf.scroll_into_view_if_needed()
                    kasten = knopf.bounding_box()
                    check(knopf.is_enabled() and bool(kasten) and kasten["x"] >= 0
                          and kasten["x"] + kasten["width"] <= breite, f"{sprache} {breite}: Knopf {kasten}")
                    ueber = s_.evaluate("""() => { const f = document.querySelector('.fuss-04');
                        return f.scrollWidth - f.clientWidth; }""")
                    check(ueber <= 1, f"{sprache} {breite}: der Fuss von 04 laeuft {ueber} px ueber")
                    with s_.expect_file_chooser() as wahl:
                        knopf.click()
                    with s_.expect_download() as laden:
                        wahl.value.set_files({"name": "Brief_masc_and_tags.txt", "mimeType": "text/plain",
                                              "buffer": b"Aus [CITY_1]"})
                    check(laden.value.suggested_filename == "Brief_unmasked.txt"
                          and Path(laden.value.path()).read_text() == "Aus Olten",
                          f"{sprache} {breite}: {laden.value.suggested_filename}")
                    s_.close()
            if len(failures) == vor:
                print("   OK   Auswahl, Herunterladen und Platz im Fuss, vier Sprachen, breit und am Handy")

            print("\n17. WebP wird im Browser zu PNG, mehrere Dateien werden ein Text (seit 3.5.0)")
            vor = len(failures)
            s_ = mit_namen(browser.new_page())
            s_.goto(adresse)
            bereit(s_)
            willkommen_zu(s_)
            m = s_.evaluate("""async () => {
                const c = document.createElement('canvas'); c.width = 40; c.height = 20;
                c.getContext('2d').fillRect(0, 0, 20, 20);
                const webp = await new Promise((r) => c.toBlob(r, 'image/webp'));
                const neu = await alsLesbaresBild(new File([webp], 'Foto.Ausweis.webp'));
                const b = new Uint8Array(await neu.arrayBuffer());
                const bild = await createImageBitmap(neu);
                c.getContext('2d').drawImage(bild, 0, 0);
                const kaputt = new File(['x'], 'a.webp'), txt = new File(['x'], 'a.txt');
                return { art: webp.type, name: neu.name, kopf: [...b.slice(1, 4)].map((x) => String.fromCharCode(x)).join(''),
                    masse: [bild.width, bild.height], punkte: [...c.getContext('2d').getImageData(5, 5, 1, 1).data,
                        ...c.getContext('2d').getImageData(35, 5, 1, 1).data],
                    gleich: await alsLesbaresBild(kaputt) === kaputt && await alsLesbaresBild(txt) === txt }; }""")
            check(m == {"art": "image/webp", "name": "Foto.Ausweis.png", "kopf": "PNG", "masse": [40, 20],
                        "punkte": [0, 0, 0, 255, 255, 255, 255, 255], "gleich": True}, f"{m}")
            s_.set_input_files("#datei", [{"name": n, "mimeType": "text/plain", "buffer": i} for n, i in (
                ("a.txt", b"Erste"), ("b.rtf", b"{\\rtf1 Zw\\'e4te}"), ("c.json", b'{"n":"Dr\\u00fctte"}'))])
            s_.wait_for_function("() => !z.laeuft && z.orig.includes('Drütte')", timeout=20000)
            text17 = s_.input_value("#orig")
            check(all(w in text17 for w in ("Erste", "Zwäte", '"Drütte"')), f"drei Dateien: {text17!r}")
            s_.close()
            if len(failures) == vor:
                print("   OK   Name, Format, Masse, durchsichtig wird weiss, Unlesbares geht unveraendert weiter")

            print("\n18. Sehr schmale Handys: nichts ragt hinaus, in vier Sprachen (seit 3.5.0)")
            vor = len(failures)
            for breite in (360, 340, 320):
                s_ = mit_namen(browser.new_page(viewport={"width": breite, "height": 640}))
                s_.goto(adresse)
                bereit(s_)
                willkommen_zu(s_)
                for l_ in ("de", "fr", "it", "en"):
                    s_.evaluate("(l) => spracheWaehlen(l)", l_)
                    s_.wait_for_function("(l) => document.documentElement.lang.startsWith(l)", arg=l_)
                    grund = zu_breit(s_)
                    check(grund is None, f"{breite} {l_}: {grund}")
                    rechts = s_.evaluate("() => document.getElementById('ansicht-ki').getBoundingClientRect().right")
                    check(rechts <= breite + 0.5, f"{breite} {l_}: der Schritt 2 endet bei {rechts}")
                s_.close()
            if len(failures) == vor:
                print("   OK   360, 340 und 320 px")

            print("\n19. Fuenf Formate zusammen: maskiert im ZIP und wieder zurueck (seit 3.5.0)")
            vor = len(failures)
            def pack(teile):
                b = io.BytesIO()
                with zipfile.ZipFile(b, "w") as z_:
                    for n_, i_ in {"[Content_Types].xml": ct, **teile}.items():
                        z_.writestr(n_, i_)
                return b.getvalue()
            OX, OD = "http://schemas.openxmlformats.org/", "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            def bez(art, ziel):
                return (f'<Relationships xmlns="{OX}package/2006/relationships"><Relationship Id="r1" '
                        f'Type="{OD}/{art}" Target="{ziel}"/></Relationships>')
            ct = f'<Types xmlns="{OX}package/2006/content-types"/>'
            mail = "ida.zumsteg@example.ch"
            W, S, P, A = (OX + x + "/2006/main" for x in ("wordprocessingml", "spreadsheetml", "presentationml", "drawingml"))
            fuenf = {
                "Brief.docx": pack({"_rels/.rels": bez("officeDocument", "word/document.xml"), "word/document.xml":
                    f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>Mail {mail}</w:t></w:r></w:p></w:body></w:document>'}),
                "Liste.xlsx": pack({"_rels/.rels": bez("officeDocument", "xl/workbook.xml"), "xl/workbook.xml":
                    f'<workbook xmlns="{S}" xmlns:r="{OD}"><sheets><sheet name="T" sheetId="1" r:id="r1"/></sheets></workbook>',
                    "xl/_rels/workbook.xml.rels": bez("worksheet", "worksheets/sheet1.xml"), "xl/worksheets/sheet1.xml":
                    f'<worksheet xmlns="{S}"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>{mail}</t></is></c></row></sheetData></worksheet>'}),
                "Folien.pptx": pack({"_rels/.rels": bez("officeDocument", "ppt/presentation.xml"), "ppt/presentation.xml":
                    f'<p:presentation xmlns:p="{P}" xmlns:r="{OD}"><p:sldIdLst><p:sldId id="256" r:id="r1"/></p:sldIdLst></p:presentation>',
                    "ppt/_rels/presentation.xml.rels": bez("slide", "slides/slide1.xml"), "ppt/slides/slide1.xml":
                    f'<p:sld xmlns:p="{P}" xmlns:a="{A}"><p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>{mail}</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>'}),
                "Seite.html": f'<p>Mail <a href="mailto:{mail}">{mail}</a></p>'.encode(),
                "Notiz.txt": f"Mail {mail}\r\n".encode()}
            s_ = mit_namen(browser.new_page())
            s_.goto(adresse)
            bereit(s_)
            willkommen_zu(s_)
            als = lambda d: [{"name": n, "mimeType": "application/octet-stream", "buffer": i} for n, i in d.items()]
            s_.set_input_files("#datei", als(fuenf))
            s_.wait_for_function("() => !z.laeuft && z.dateien.length === 5", timeout=60000)
            s_.click("#knopf-maskieren")
            s_.wait_for_function("() => !z.laeuft && z.antwort", timeout=60000)
            check(list(s_.evaluate("() => z.antwort.woerterbuch").values()) == [mail], "nicht genau ein Eintrag fuer dieselbe Adresse")
            s_.evaluate("() => { for (const k of ['willkommen', 'frage']) document.getElementById(k).hidden = true; }")
            def geladen(tun):
                with s_.expect_download(timeout=60000) as d_:
                    tun()
                with zipfile.ZipFile(d_.value.path()) as z_:
                    check(z_.testzip() is None, "das ZIP ist kaputt")
                    return {n_: z_.read(n_) for n_ in z_.namelist()}
            zu = geladen(lambda: s_.click("#knopf-dok-tags"))
            check(sorted(zu) == sorted(n.replace(".", "_masc_and_tags.") for n in fuenf), f"im ZIP: {sorted(zu)}")
            for n_, i_ in zu.items():
                t_ = lies_daten(i_, n_)[0].text
                check(mail not in t_ and "[EMAIL_1]" in t_, f"{n_}: {t_!r}")
            s_.wait_for_function("() => !z.laeuft")
            offen = geladen(lambda: s_.set_input_files("#datei-antwort", als(zu)))
            check(sorted(offen) == sorted(n.replace(".", "_unmasked.") for n in fuenf), f"zurueck: {sorted(offen)}")
            for n_, i_ in offen.items():
                t_ = lies_daten(i_, n_)[0].text
                check(mail in t_ and "[EMAIL" not in t_, f"{n_}: {t_!r}")
            check(offen.get("Seite_unmasked.html") == fuenf["Seite.html"] and offen.get("Notiz_unmasked.txt") == fuenf["Notiz.txt"],
                  "HTML oder Text nicht Byte fuer Byte wie vorher")
            s_.close()
            if len(failures) == vor:
                print("   OK   Word, Excel, PowerPoint, HTML und Text: ein Platzhalter, Namen der Dateien, echte Daten zurueck")

            print("\n20. PDF, gesperrtes PDF, Bild, Mail und Text in einem ZIP (seit 3.5.0)")
            vor = len(failures)
            def pdf_mit(zeile, **art):
                with pymupdf.open() as p_:
                    p_.new_page(width=420, height=200).insert_text((40, 80), zeile, fontsize=18)
                    return p_.tobytes(**art), p_[0].get_pixmap(dpi=150).tobytes("png")
            satz = f"Mail {mail} heute"
            offen_, bild_ = pdf_mit(satz)
            zu_, _ = pdf_mit(satz, encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="geheim", owner_pw="anders")
            gemischt = {
                "Offen.pdf": offen_, "Gesperrt.pdf": zu_, "Foto.png": bild_,
                "Post.eml": f"From: {mail}\nTo: b@example.ch\nSubject: Termin\n\n{satz}\n".encode(),
                "Notiz.txt": satz.encode()}
            if not ocr.verfuegbar():
                gemischt.pop("Foto.png")
            s_ = mit_namen(browser.new_page())
            s_.goto(adresse)
            bereit(s_)
            willkommen_zu(s_)
            s_.set_input_files("#datei", als(gemischt))
            # Die Frage nennt die Datei, sonst weiss niemand, welches Passwort gemeint ist.
            for eintrag, schluessel in (("falsch", "passwortFrage"), ("geheim", "passwortFalsch")):
                soll = "Gesperrt.pdf\n" + s_.evaluate("(k) => t()[k]", schluessel)
                s_.wait_for_function("(x) => !document.getElementById('frage').hidden"
                                     " && document.getElementById('frage-text').textContent === x", arg=soll, timeout=60000)
                s_.keyboard.type(eintrag)
                s_.keyboard.press("Enter")
            s_.wait_for_function("(n) => !z.laeuft && z.dateien.length === n", arg=len(gemischt), timeout=60000)
            s_.click("#knopf-maskieren")
            s_.wait_for_function("() => !z.laeuft && z.antwort", timeout=60000)
            s_.evaluate("() => { for (const k of ['willkommen', 'frage']) document.getElementById(k).hidden = true; }")
            zu = geladen(lambda: s_.click("#knopf-dok-tags"))
            check(sorted(zu) == sorted(n.replace(".eml", ".txt").replace(".", "_masc_and_tags.") for n in gemischt),
                  f"im ZIP: {sorted(zu)}")
            for n_, i_ in zu.items():
                t_ = lies_daten(i_, n_)[0].text
                # Eine einzige Zeile mit Balken liest die Texterkennung nicht mehr sicher.
                check("zumsteg" not in t_.lower() and ("heute" in t_ or n_.endswith(".png")), f"{n_}: {t_!r}")
            s_.close()
            # Kein Passwort: nur diese Datei fehlt, und ihre Meldung nennt sie.
            s_ = mit_namen(browser.new_page())
            s_.goto(adresse)
            bereit(s_)
            willkommen_zu(s_)
            s_.set_input_files("#datei", als({n: gemischt[n] for n in ("Gesperrt.pdf", "Notiz.txt")}))
            s_.wait_for_function("() => !document.getElementById('frage').hidden", timeout=20000)
            s_.click("#frage-nein")
            s_.wait_for_function("() => !z.laeuft && z.dateien.length === 1", timeout=20000)
            check("Gesperrt.pdf" in s_.text_content("#fehler"), "die Meldung nennt das gesperrte PDF nicht")
            s_.close()
            if len(failures) == vor:
                print("   OK   alle Arten im ZIP ohne Wert, das Passwort wird mitten im Stapel erfragt")

            print("\n21. Langsames Netz: der Balken zeigt das Uebertragen, hin und zurueck (seit 3.5.0)")
            vor = len(failures)
            s_ = mit_namen(browser.new_page())
            s_.goto(adresse)
            bereit(s_)
            willkommen_zu(s_)
            netz = s_.context.new_cdp_session(s_)
            netz.send("Network.enable")
            tempo = 250 * 1024
            netz.send("Network.emulateNetworkConditions", {
                "offline": False, "latency": 20, "downloadThroughput": tempo, "uploadThroughput": tempo})
            s_.evaluate("""() => { z.sprache = "de"; window.gesehen21 = [];
                new MutationObserver(() => window.gesehen21.push([document.getElementById("lauf-schritt").textContent,
                    parseInt(document.getElementById("lauf-wort").textContent, 10)]))
                  .observe(document.getElementById("lauf"), { childList: true, subtree: true, characterData: true }); }""")
            gross21 = ("Renate Zumsteg wohnt in Bern. " * 24000).encode()
            s_.set_input_files("#datei", {"name": "Lang.txt", "mimeType": "text/plain", "buffer": gross21})
            s_.wait_for_function("() => !z.laeuft && z.datei", timeout=30000)

            def anteile(art: str) -> list[int]:
                return [n for w, n in s_.evaluate("() => window.gesehen21.filter((e) => e[1] !== null)") if w == art]
            hoch = anteile("Datei wird übertragen")
            check(len(set(hoch)) >= 3 and hoch == sorted(hoch), f"Hochladen nicht gezeigt: {hoch[:12]}")
            groesse = s_.evaluate("""async () => {
                z.laeuft = true;
                const a = await holeDokument(z.datei, { "[FULLNAME_1]": "Zumsteg" }, true, null);
                z.laeuft = false; laufAus();
                const t = await a.blob.text();
                return [a.name, t.length, t.includes("Zumsteg"), z.uebertragung]; }""")
            check(groesse[0].startswith("Lang") and groesse[1] > 700000 and groesse[2:] == [False, None],
                  f"die Datei kam nicht heil zurueck: {groesse}")
            runter = anteile("Ergebnis wird abgeholt")
            check(len(set(runter)) >= 3, f"Abholen nicht gezeigt: {runter[:12]}")
            # Ist alles uebertragen, rechnet der Server: die Anzeige steht nicht auf 100 % still.
            stand = s_.evaluate("""async () => {
                const da = []; const horche = () => da.push(z.uebertragung ? z.uebertragung.art : "weg");
                document.addEventListener("uebertragung", horche);
                z.laeuft = true;
                await holeDokument(z.datei, { "[FULLNAME_1]": "Zumsteg" }, true, null);
                z.laeuft = false; laufAus(); document.removeEventListener("uebertragung", horche);
                return da; }""")
            check("weg" in stand and stand[stand.index("weg") - 1] == "hoch", f"nach dem Uebertragen nicht neu gezeichnet: {stand[-4:]}")
            # Abbrechen mitten im Hochladen: gemeldet wie immer, nichts bleibt stehen.
            s_.evaluate("""() => { window.lauf21 = ablegen(new File([new Uint8Array(3e6).fill(97)], "Weg.txt")); }""")
            s_.wait_for_function("() => z.uebertragung && z.uebertragung.anteil > 0", timeout=10000)
            s_.evaluate("() => warteAbbrechen()")
            s_.evaluate("() => window.lauf21")
            check(s_.evaluate("() => !z.laeuft && !z.uebertragung && document.getElementById('warten').hidden")
                  and "Abgebrochen" in s_.inner_text("#fehler"), f"nach dem Abbruch: {s_.inner_text('#fehler')!r}")
            s_.close()
            if len(failures) == vor:
                print("   OK   Prozente beim Hochladen und Abholen, Abbrechen mitten drin")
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
