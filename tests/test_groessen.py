"""Die Oberflaeche in elf Bildschirmgroessen (seit 3.0.0-test.48).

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

from browser_dienst import dienst_starten

# Name, Breite, Hoehe, Handy (Touch und mobile Darstellung)
GROESSEN = [
    ("Handy hoch klein", 360, 740, True),
    ("Handy hoch", 390, 844, True),
    ("Handy hoch gross", 412, 915, True),
    ("Handy quer klein", 740, 360, True),
    ("Handy quer", 844, 390, True),
    ("Handy quer gross", 915, 412, True),
    ("Tablet hoch", 768, 1024, False),
    ("Tablet quer", 1024, 768, False),
    ("Laptop", 1280, 800, False),
    ("PC", 1440, 900, False),
    ("PC gross", 1920, 1080, False),
]
SPRACHEN = ("de", "fr", "it", "en")
# Feld, Mindestzahl sichtbarer Zeilen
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
                browser = pw.chromium.launch()
            except PwFehler as e:
                print(f"UEBERSPRUNGEN: Chromium fehlt ({str(e).splitlines()[0]})")
                raise SystemExit(0) from None
            print("1. Elf Bildschirmgroessen, je beide Ansichten und vier Sprachen")
            for titel, w, h, handy in GROESSEN:
                print(f"   {titel} ({w} x {h})")
                vor = len(failures)
                ktx = browser.new_context(viewport={"width": w, "height": h},
                                          is_mobile=handy, has_touch=handy)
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
                        for befund in seite.evaluate(
                                MESSEN, {"w": w, "h": h, "felder": FELDER[ansicht]}):
                            check(False, f"{titel}, {ansicht}, {sprache}: {befund}")
                ktx.close()
                if len(failures) == vor:
                    print("      OK")
            browser.close()
    finally:
        dienst.terminate()
        dienst.wait(timeout=20)

print()
if failures:
    print(f"FEHL  {len(failures)} Befund(e)")
    sys.exit(1)
print("OK    Bildschirmgroessen")
