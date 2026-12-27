"""Die Oberflaeche in zwoelf Bildschirmgroessen (seit 3.0.0-test.48).

Anlass (Meldung 18.12.2026): auf dem Handy quer blieben dem Textfeld 16 px,
man konnte nicht einmal hineinschreiben. Keine Pruefung hatte je eine
niedrige Hoehe geladen; `test_browser.py` misst nur 1400 x 900 und das
Handy hoch. Diese Pruefung laeuft in der Pruefreihe, also vor jeder
Teststufe: keine Fassung geht hinaus, ohne dass alle Groessen durch sind.

Je Groesse, Ansicht (Maskieren, Mit KI weiterarbeiten) und Sprache:
  1. nichts ragt seitlich hinaus;
  2. die Textfelder zeigen genug Zeilen (01 und 04 acht, das Promptfeld vier);
  3. die Kopfzeile belegt hoechstens ein Viertel der Hoehe;
  4. kein Knopf ragt aus dem Fenster, keiner ueberlappt einen anderen;
  5. keine Beschriftung ist abgeschnitten.

Der Dienst startet wie in `test_browser.py` mit `--ohne-modell` in einem
leeren Konfigurationsordner. Ohne Playwright oder Chromium: uebersprungen.

    python3 tests/test_groessen.py
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from playwright.sync_api import Error as PwFehler
    from playwright.sync_api import sync_playwright
except ImportError:
    print("UEBERSPRUNGEN: Playwright nicht installiert (requirements-dev.txt).")
    raise SystemExit(0)

import pymupdf
from browser_dienst import chromium, dienst_starten, mit_namen

# Name, Breite, Hoehe, Handy (Touch und mobile Darstellung)
GROESSEN = [
    ("Handy hoch klein", 360, 740, True),
    ("Handy hoch", 390, 844, True),
    ("Handy hoch gross", 412, 915, True),
    # Seit 3.5.0: was unter der Adressleiste des Browsers wirklich zu sehen
    # ist, und 320 Punkte (alte Handys, 400 % Zoom am PC, WCAG 1.4.10).
    ("Handy mit Adressleiste", 360, 560, True),
    ("iPhone SE im Safari", 375, 553, True),
    ("Sehr schmal", 320, 568, True),
    ("Handy quer klein", 740, 360, True),
    ("Handy quer", 844, 390, True),
    ("Handy quer gross", 915, 412, True),
    ("Tablet hoch", 768, 1024, False),
    ("Tablet quer", 1024, 768, False),
    ("Laptop", 1280, 800, False),
    # Knapp ueber der Grenze zu nebeneinander: der Sendehinweis bricht ueber
    # den Knopf um (Meldung 21.12.2026, Fenster des Anwenders).
    ("PC schmal", 1304, 1040, False),
    ("PC", 1440, 900, False),
    ("PC gross", 1920, 1080, False),
]
SPRACHEN = ("de", "fr", "it", "en")
# Ein Ordner hier legt Bilder ab, zum Ansehen.
BILDER = os.environ.get("MASCHERA_PRUEFBILDER", "")
# Feld, Mindestzahl sichtbarer Zeilen. Unter der Adressleiste (500 bis 600
# Punkte hoch) vier: der Hinweis «ohne Modell», den nur die Pruefung zeigt,
# nimmt dort drei weitere.
# Das Promptfeld teilt sich die Karte 03 untereinander mit der offenen
# Vorschau, halb und halb (Entscheid 18.12.2026); auf dem kleinsten Handy
# bleiben ihm knapp drei Zeilen. Quer ist die Vorschau zu, dort hat es mehr.
FELDER = {"maske": [["orig", 8]], "ki": [["prompt", 2.5], ["antwort04", 8]]}

MESSEN = """(o) => {
  const p = [], vw = o.w, vh = o.h;
  const name = (e) => e.id || e.getAttribute('class') || e.tagName;
  const breit = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
  if (breit > vw + 1) p.push(`seitlich ${breit} px bei ${vw} px Fenster`);
  const kopf = document.getElementById('kopfzeile').getBoundingClientRect().height;
  if (kopf > vh * 0.25) p.push(`Kopfzeile ${Math.round(kopf)} px von ${vh} px`);
  for (const [id, min] of o.felder) {
    const e = document.getElementById(id);
    if (!e || e.offsetParent === null) { p.push(`${id} nicht sichtbar`); continue; }
    const lh = parseFloat(getComputedStyle(e).lineHeight) || 20;
    const zeilen = e.clientHeight / lh;
    if (zeilen < min - 0.05) p.push(`${id}: ${zeilen.toFixed(1)} Zeilen statt ${min}`);
  }
  const knoepfe = [...document.querySelectorAll('button.tat, button.imfeld, a.tat')]
    .filter((b) => b.offsetParent !== null && b.getClientRects().length
      && !b.closest('[hidden], .dienstmenu, .dokumentmenu, .kontext, #willkommen, #anleitung'));
  const kasten = knoepfe.map((b) => [b, b.getBoundingClientRect()]);
  for (const [b, r] of kasten) {
    if (r.left < -1 || r.right > vw + 1) p.push(`${name(b)} ragt seitlich hinaus`);
    if (b.scrollWidth > b.clientWidth + 1) p.push(`${name(b)}: Inhalt breiter als der Knopf`);
    for (const s of b.querySelectorAll('span')) {
      const cs = getComputedStyle(s);
      if (cs.display === 'none' || s.clientWidth === 0) continue;
      if (s.scrollWidth > s.clientWidth + 1) p.push(`${name(b)}: «${s.textContent.trim()}» abgeschnitten`);
    }
  }
  // Was beim Rollen oben stehen bleibt (Kopf- und Schrittzeile), liegt
  // gewollt ueber der Karte darunter; das ist keine Ueberlappung im Aufbau.
  const steht = (e) => {
    for (let a = e; a; a = a.parentElement) {
      if (/sticky|fixed/.test(getComputedStyle(a).position)) return true;
    }
    return false;
  };
  for (let i = 0; i < kasten.length; i++) {
    for (let j = i + 1; j < kasten.length; j++) {
      const [a, ra] = kasten[i], [b, rb] = kasten[j];
      if (steht(a) !== steht(b)) continue;
      const x = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left);
      const y = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
      if (x > 1.5 && y > 1.5) p.push(`${name(a)} ueberlappt ${name(b)}`);
    }
  }
  return p;
}"""

LINIEN = """() => {
  const sicht = e => e && e.offsetParent !== null;
  const karten = ['b01', 'b02', 'bvok', 'b03', 'b04', 'b05'].map(i => document.getElementById(i))
    .filter(sicht).map(e => Math.round(e.getBoundingClientRect().bottom));
  const knoepfe = [...document.querySelectorAll(
      'main.raster .unterleiste button.tat, #weiterleiste > button.tat')]
    .filter(sicht).map(b => Math.round(b.getBoundingClientRect().bottom));
  return {karten, knoepfe, gestapelt: document.querySelector('.reiter02') !== null
          && getComputedStyle(document.querySelector('.reiter02')).display !== 'none'};
}"""

# Der Abstand von der Karte zu ihrem Hauptknopf: ueberall `--spalt`.
ABSTAND = """() => {
  const sicht = e => e && e.offsetParent !== null;
  const spalt = document.createElement('i');
  spalt.style.cssText = 'position:absolute;height:var(--spalt)';
  document.querySelector('main.raster').append(spalt);
  const soll = spalt.getBoundingClientRect().height; spalt.remove();
  return [['b01', 'unter01'], ['b03', 'unter03'], ['b04', 'unter04'], ['b05', 'unter05']]
    .map(([k, l]) => [document.getElementById(k), document.querySelector(`#${l} button.tat`)])
    .filter(([k, b]) => sicht(k) && sicht(b))
    .map(([k, b]) => [k.id, b.getBoundingClientRect().top - k.getBoundingClientRect().bottom - soll])
    .filter(([, d]) => Math.abs(d) > 1).map(([i, d]) => `${i}: ${d.toFixed(1)}px daneben`);
}"""

# `MASCHERA_PRUEFBROWSER=firefox` oder `webkit` misst mit der anderen Engine
# (Safari ist WebKit); Playwright braucht sie installiert.
MOTOR = os.environ.get("MASCHERA_PRUEFBROWSER", "chromium")
if MOTOR not in ("chromium", "firefox", "webkit"):
    raise SystemExit(f"MASCHERA_PRUEFBROWSER={MOTOR}: chromium, firefox oder webkit")

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


with tempfile.TemporaryDirectory() as konf:
    dienst, adresse = dienst_starten(konf)
    try:
        with sync_playwright() as pw:
            try:
                browser = chromium(pw) if MOTOR == "chromium" else getattr(pw, MOTOR).launch()
            except PwFehler as e:
                print(f"UEBERSPRUNGEN: {MOTOR} fehlt ({str(e).splitlines()[0]})")
                raise SystemExit(0) from None
            print("1. Fuenfzehn Bildschirmgroessen, je beide Ansichten und vier Sprachen")
            for titel, w, h, handy in GROESSEN:
                print(f"   {titel} ({w} x {h})")
                vor = len(failures)
                ktx = mit_namen(browser.new_context(viewport={"width": w, "height": h},
                                          has_touch=handy,
                                          # Firefox kennt `is_mobile` nicht.
                                          **({} if MOTOR == "firefox" else {"is_mobile": handy})))
                # Willkommen und Anleitung sind eigene Dialoge; gemessen wird
                # das Fenster dahinter.
                ktx.add_init_script(
                    "try { localStorage.setItem('maschera.willkommenAus', '1');"
                    " localStorage.setItem('maschera.anleitungAus', '1'); } catch (e) {}")
                seite = ktx.new_page()
                seite.goto(adresse)
                seite.wait_for_function(
                    "() => typeof z !== 'undefined' && Object.keys(z.tags).length > 0",
                    timeout=30000)
                seite.evaluate("() => { try { willkommenSchliessen(false); } catch (e) {} }")
                # Geklickt wie von Hand: liegt etwas ueber dem Knopf (im
                # Querformat bis test.47 die Kopfzeile), ist das ein Befund.
                try:
                    seite.click("#knopf-beispiel", timeout=8000)
                    seite.click("#knopf-maskieren", timeout=8000)
                    seite.wait_for_function("() => z.antwort && z.antwort.spans",
                                            timeout=60000)
                except PwFehler as e:
                    check(False, f"{titel}: Beispiel oder Maskieren nicht klickbar "
                                 f"({str(e).splitlines()[0][:120]})")
                    ktx.close()
                    continue
                for ansicht in ("maske", "ki"):
                    seite.evaluate(f"() => ansichtWaehlen('{ansicht}')")
                    for sprache in SPRACHEN:
                        seite.evaluate(f"() => spracheWaehlen('{sprache}')")
                        seite.wait_for_function(f"() => z.sprache === '{sprache}'")
                        seite.wait_for_timeout(120)
                        for befund in seite.evaluate(ABSTAND):
                            check(False, f"{titel}, {ansicht}, {sprache}: Abstand Karte "
                                         f"zu Hauptknopf, {befund}")
                        for befund in seite.evaluate(
                                MESSEN, {"w": w, "h": h, "felder": [
                                    [f, 4 if f == "orig" and 500 < h < 600 else n]
                                    for f, n in FELDER[ansicht]]}):
                            check(False, f"{titel}, {ansicht}, {sprache}: {befund}")
                # Mehrere Dateien (seit 3.5.0): der Knopf fuer das ZIP ist
                # laenger als «Word mit Tags» und steht neben «In Prompt».
                seite.evaluate("""() => { ansichtWaehlen('maske'); z.dateiText = z.orig;
                    z.dateien = Array.from({length: 30}, () => new File(['x'], 'a.txt')); zeichne(); }""")
                for sprache in SPRACHEN:
                    seite.evaluate(f"() => spracheWaehlen('{sprache}')")
                    seite.wait_for_function(f"() => z.sprache === '{sprache}'")
                    seite.wait_for_timeout(120)
                    check(seite.evaluate("() => !document.getElementById('dokgruppe').hidden"), f"{titel}: kein Knopf fuer 30 Dateien")
                    for befund in seite.evaluate(MESSEN, {"w": w, "h": h, "felder": []}):
                        check(False, f"{titel}, 30 Dateien, {sprache}: {befund}")
                    if sprache == "de" and w in (360, 1280):
                        seite.screenshot(path=f"{BILDER}/dateien-{w}.png") if BILDER else None
                seite.evaluate("() => { z.dateien = []; zeichne(); }")
                # Nebeneinander: alle Karten enden auf einer Hoehe, alle
                # Hauptknoepfe darunter auf einer Linie, in beiden Ansichten
                # gleich (Meldung 21.12.2026).
                for sprache in SPRACHEN:
                    seite.evaluate(f"() => spracheWaehlen('{sprache}')")
                    seite.wait_for_function(f"() => z.sprache === '{sprache}'")
                    hoehen = {}
                    for ansicht in ("maske", "ki"):
                        seite.evaluate(f"() => ansichtWaehlen('{ansicht}')")
                        seite.wait_for_timeout(120)
                        hoehen[ansicht] = seite.evaluate(LINIEN)
                    if hoehen["maske"]["gestapelt"]:
                        break
                    for ansicht, h in hoehen.items():
                        check(len(set(h["karten"])) == 1 and len(set(h["knoepfe"])) == 1,
                              f"{titel}, {sprache}, {ansicht}: Karten oder Knoepfe nicht "
                              f"auf einer Linie: {h}")
                    check(hoehen["maske"]["karten"][:1] == hoehen["ki"]["karten"][:1],
                          f"{titel}, {sprache}: Karten enden je Ansicht anders: {hoehen}")
                ktx.close()
                if len(failures) == vor:
                    print("      OK")
            print("2. Die offene Lasche endet genau am Rand bzw. Ring der Karte")
            # Meldung 21.12.2026 (test.62): an der Ecke der Lasche stand eine
            # Nase von 1px unter dem Ring. Gerechnet, nicht geschaetzt: ohne
            # Ring deckt die Lasche den Rand (1px), mit Ring genau den Ring.
            vor = len(failures)
            ktx = mit_namen(browser.new_context(viewport={"width": 492, "height": 1100}))
            ktx.add_init_script(
                "try { localStorage.setItem('maschera.willkommenAus', '1');"
                " localStorage.setItem('maschera.anleitungAus', '1'); } catch (e) {}")
            seite = ktx.new_page()
            seite.goto(adresse)
            seite.wait_for_function(
                "() => typeof z !== 'undefined' && Object.keys(z.tags).length > 0",
                timeout=30000)
            seite.evaluate("() => { try { willkommenSchliessen(false); } catch (e) {} }")
            LASCHE = """() => {
              const t = document.querySelector('.reiter[aria-selected="true"]');
              const k = document.querySelector('#b02');
              const a = getComputedStyle(k, '::after');
              const ring = parseFloat((a.boxShadow.match(/(\\d+(?:\\.\\d+)?)px inset/) || [0, 0])[1]);
              const farbig = !/rgba\\(0, 0, 0, 0\\)|transparent/.test(a.boxShadow);
              const kt = k.getBoundingClientRect().top;
              return {tief: t.getBoundingClientRect().bottom - kt,
                      ringEnde: farbig ? parseFloat(a.top) + ring : null,
                      rand: parseFloat(getComputedStyle(k).borderTopWidth)};
            }"""
            m = seite.evaluate(LASCHE)
            check(m["ringEnde"] is None and abs(m["tief"] - m["rand"]) < 0.5,
                  f"Lasche ohne Ring: {m}")
            seite.click("#knopf-beispiel")
            seite.click("#knopf-maskieren")
            seite.wait_for_function("() => z.antwort && z.antwort.spans", timeout=60000)
            seite.wait_for_timeout(400)
            m = seite.evaluate(LASCHE)
            check(m["ringEnde"] is not None and abs(m["tief"] - m["ringEnde"]) < 0.5,
                  f"Lasche mit Ring: {m}")
            ktx.close()
            # Meldung 22.12.2026: unter der offenen Lasche stand eine feine
            # Linie. Rand und Ring runden je fuer sich auf Geraetepixel; im
            # Bild gemessen, bei gebrochener Vergroesserung.
            for faktor in (1, 1.25, 1.5382):
                ktx = mit_namen(browser.new_context(viewport={"width": 1054, "height": 759},
                                          device_scale_factor=faktor))
                ktx.add_init_script(
                    "try { localStorage.setItem('maschera.willkommenAus', '1');"
                    " localStorage.setItem('maschera.anleitungAus', '1'); } catch (e) {}")
                seite = ktx.new_page()
                seite.goto(adresse)
                seite.wait_for_function(
                    "() => typeof z !== 'undefined' && Object.keys(z.tags).length > 0",
                    timeout=30000)
                seite.evaluate("() => { try { willkommenSchliessen(false); } catch (e) {} }")
                seite.click("#knopf-beispiel")
                seite.click("#knopf-maskieren")
                seite.wait_for_function("() => z.antwort && z.antwort.spans", timeout=60000)
                for lasche in ("reiter-text", "reiter-vok"):
                    seite.click(f"#{lasche}")
                    seite.wait_for_timeout(500)
                    x, unten = seite.evaluate(
                        "i => { const r = document.getElementById(i).getBoundingClientRect();"
                        " return [r.left + 12, r.bottom]; }", lasche)
                    bild = pymupdf.Pixmap(seite.screenshot())
                    farben = {bild.pixel(int(x * faktor), y)[:3]
                              for y in range(int((unten - 5) * faktor), int((unten + 5) * faktor))}
                    check(len(farben) == 1,
                          f"Linie unter {lasche} bei Faktor {faktor}: {sorted(farben)}")
                ktx.close()
            if len(failures) == vor:
                print("   OK   ohne Ring bis zum Rand, mit Ring bis zum Ende, keine Linie darunter")

            print("3. Waehrend des Wartens ist der Rest der Seite gesperrt")
            # Meldung 21.12.2026 (M2): waehrend «PDF wird erstellt» liess sich
            # weiterklicken. Nebeneinander sitzt der Dialog in der Karte,
            # untereinander auf der Seite; in beiden bleibt nur er bedienbar.
            vor = len(failures)
            SPERRE = """() => {
              const frei = (s) => { const e = document.querySelector(s); return !!e && !e.closest('[inert]'); };
              warteAuf('b02', 'x', 'dokument');
              const r = {neu: frei('.neu-oben'), kopf: frei('header button'), b01: frei('#b01'),
                         ab: frei('#knopf-warten-ab')};
              warteAbbrechen(); warteZu();
              r.nachher = frei('.neu-oben') && frei('header button') && frei('#b01');
              return r;
            }"""
            for breite, hoehe in ((1440, 900), (412, 915)):
                ktx = mit_namen(browser.new_context(viewport={"width": breite, "height": hoehe}))
                ktx.add_init_script(
                    "try { localStorage.setItem('maschera.willkommenAus', '1');"
                    " localStorage.setItem('maschera.anleitungAus', '1'); } catch (e) {}")
                seite = ktx.new_page()
                seite.goto(adresse)
                seite.wait_for_function(
                    "() => typeof z !== 'undefined' && Object.keys(z.tags).length > 0",
                    timeout=30000)
                seite.evaluate("() => { try { willkommenSchliessen(false); } catch (e) {} }")
                m = seite.evaluate(SPERRE)
                check(not m["neu"] and not m["kopf"] and not m["b01"] and m["ab"] and m["nachher"],
                      f"Sperre {breite}x{hoehe}: {m}")
                ktx.close()
            if len(failures) == vor:
                print("   OK   nebeneinander und untereinander, danach wieder frei")
            browser.close()
    finally:
        dienst.terminate()
        dienst.wait(timeout=20)

print()
if failures:
    print(f"FEHL  {len(failures)} Befund(e)")
    sys.exit(1)
print("OK    Bildschirmgroessen")
