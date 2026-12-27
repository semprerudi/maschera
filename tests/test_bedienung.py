"""Mit der Maus und fuer Vorleseprogramme (seit 3.5.0), in einem echten Browser.

Der Rechtsklick im maskierten Text ist der Weg, eine Luecke von Hand zu
schliessen, und lief bis 3.4 nur gegen die Attrappe in `test_oberflaeche.js`.
Dienst und Rueckfall ohne Chromium wie in `test_browser.py`.

    python3 tests/test_bedienung.py
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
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

failures: list[str] = []

# Dieselbe Wahl wie in `test_groessen.py`.
MOTOR = os.environ.get("MASCHERA_PRUEFBROWSER", "chromium")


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
    # Die Anleitung geht eine Sekunde nach dem ersten Maskieren von selbst auf
    # und lag am 23.12.2026 auf GitHub ueber dem Knopf, den Punkt 12 klickt.
    # Die Marke, nicht `z.anleitungFaellig`: das setzt erst das Maskieren.
    seite.evaluate("() => { willkommenSchliessen(false); markeSetzen('anleitung', true); }")
    seite.wait_for_selector("#willkommen", state="hidden")


# Was ein Vorleseprogramm und schwache Augen brauchen (WCAG 2.2, 1.1.1, 1.4.3,
# 4.1.2): jede Bedienung hat einen Namen, jedes Bild einen Text, jeder Text
# genug Kontrast. Gibt die Befunde zurueck und wie viele Texte gemessen wurden.
BEDIENBAR = """() => {
  const sicht = (e) => { const r = e.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && !e.closest("[hidden], [inert]")
      && e.checkVisibility({ opacityProperty: true, visibilityProperty: true }); };
  const wer = (e) => e.id ? "#" + e.id : e.tagName + "." + (e.className.baseVal ?? e.className);
  const name = (e) => [e.getAttribute("aria-label"), e.innerText, e.title, e.placeholder,
    ...[...(e.labels || [])].map((l) => l.textContent),
    ...(e.getAttribute("aria-labelledby") || "").split(/\\s+/).map((i) => (document.getElementById(i) || {}).textContent)]
    .some((t) => (t || "").trim());
  const aus = [];
  for (const e of document.querySelectorAll("button, a[href], input:not([type=hidden]), select, textarea, [tabindex='0']")) {
    if (sicht(e) && !name(e)) aus.push("ohne Namen: " + wer(e));
  }
  const ids = [...document.querySelectorAll("[id]")].map((e) => e.id);
  for (const i of new Set(ids.filter((x, n) => ids.indexOf(x) !== n))) aus.push("Kennung doppelt: " + i);
  for (const b of document.images) if (sicht(b) && !b.hasAttribute("alt")) aus.push("Bild ohne Alternativtext: " + wer(b));
  const flaeche = document.createElement("canvas"); flaeche.width = flaeche.height = 1;
  const cx = flaeche.getContext("2d", { willReadFrequently: true });
  const rgba = (c) => { cx.clearRect(0, 0, 1, 1); cx.fillStyle = c; cx.fillRect(0, 0, 1, 1);
    const d = cx.getImageData(0, 0, 1, 1).data; return [d[0], d[1], d[2], d[3] / 255]; };
  const hell = (c) => { const [r, g, b] = c.map((v) => v / 255).map((v) => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const ueber = (o, u) => [0, 1, 2].map((i) => o[i] * o[3] + u[i] * (1 - o[3]));
  const grund = (e) => { const lagen = [];
    for (let k = e; k; k = k.parentElement) { const s = getComputedStyle(k);
      if (s.backgroundImage !== "none") return null;
      lagen.push(rgba(s.backgroundColor)); if (lagen.at(-1)[3] > 0.999) break; }
    return lagen.reverse().reduce((u, o) => ueber(o, u), [255, 255, 255]); };
  const texte = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const gesehen = new Set();
  while (texte.nextNode()) {
    const e = texte.currentNode.parentElement;
    if (!texte.currentNode.data.trim() || gesehen.has(e) || !sicht(e) || e.closest(":disabled:not(.haupt, .hinaus-weg), [aria-disabled=true]")) continue;
    // Gesperrte Hauptknoepfe sind ebenso zu lesen: ihr Name sagt, was als Naechstes kommt.
    const aus_ = e.closest(":disabled"); if (aus_ && getComputedStyle(aus_).opacity < 1) aus.push("blass: " + wer(aus_));
    gesehen.add(e);
    const b = grund(e); if (!b) continue;
    const s = getComputedStyle(e), h = [hell(ueber(rgba(s.color), b)), hell(b)].sort((x, y) => y - x);
    const wert = (h[0] + 0.05) / (h[1] + 0.05), px = parseFloat(s.fontSize);
    const gross = px >= 24 || (px >= 18.66 && Number(s.fontWeight) >= 700);
    if (wert < (gross ? 3 : 4.5) - 0.02) aus.push("Kontrast " + wert.toFixed(2) + ": " + wer(e));
  }
  return [aus, gesehen.size];
}"""


with tempfile.TemporaryDirectory() as konf:
    dienst, adresse = dienst_starten(konf)
    try:
        with sync_playwright() as pw:
            try:
                browser = chromium(pw) if MOTOR == "chromium" else getattr(pw, MOTOR).launch()
            except PwFehler as e:
                print(f"UEBERSPRUNGEN: {MOTOR} fehlt ({str(e).splitlines()[0]}); "
                      f"einmal: python3 -m playwright install {MOTOR}")
                raise SystemExit(0) from None
            mail = "ida.zumsteg@example.ch"
            print("\n1. Mit der Maus: Datei hineinziehen, Rechtsklick korrigiert (seit 3.5.0)")
            vor = len(failures)
            for breite, hoehe in ((1280, 800), (390, 700)):
                s_ = mit_namen(browser.new_page(viewport={"width": breite, "height": hoehe}))
                s_.goto(adresse)
                bereit(s_)
                willkommen_zu(s_)
                s_.evaluate("""(text) => {
                  const d = new DataTransfer();
                  d.items.add(new File([text], "Notiz.txt", { type: "text/plain" }));
                  const ziel = document.getElementById("b01");
                  for (const art of ["dragenter", "dragover", "drop"]) {
                    ziel.dispatchEvent(new DragEvent(art, { bubbles: true, cancelable: true, dataTransfer: d }));
                  }
                }""", f"Post an {mail} nach Thun, Vermerk Rotmilan.")
                s_.wait_for_function("() => !z.laeuft && z.orig.includes('Rotmilan')", timeout=20000)
                s_.click("#knopf-maskieren")
                s_.wait_for_function("() => !z.laeuft && z.antwort", timeout=20000)
                s_.evaluate("() => { for (const k of ['willkommen', 'frage']) document.getElementById(k).hidden = true; }")
                def rechts(wort, s_=s_, breite=breite, hoehe=hoehe):
                    # Warten, bis die Stelle zwanzig Bilder lang still steht: nach dem
                    # Maskieren ordnet sich die Seite noch, und Rollen schliesst das Menue.
                    k = s_.evaluate("""async (w) => {
                      const g = document.createTreeWalker(document.getElementById("maskiert"), NodeFilter.SHOW_TEXT);
                      const r = document.createRange();
                      while (g.nextNode()) {
                        const i = g.currentNode.data.indexOf(w);
                        if (i < 0) continue;
                        g.currentNode.parentElement.scrollIntoView({ block: "center" });
                        r.setStart(g.currentNode, i); r.setEnd(g.currentNode, i + w.length);
                        let vorher = "", still = 0, b;
                        for (let n = 0; n < 300 && still < 20; n++) {
                          await new Promise(requestAnimationFrame);
                          b = r.getBoundingClientRect();
                          const jetzt = [b.left, b.top, b.width].join();
                          still = jetzt === vorher ? still + 1 : 0;
                          vorher = jetzt;
                        }
                        return [b.left + b.width / 2, b.top + b.height / 2];
                      }
                    }""", wort)
                    check(k is not None, f"{breite}: «{wort}» steht nicht in 02")
                    s_.mouse.click(k[0], k[1], button="right")
                    m = s_.locator("#kontext").bounding_box()
                    check(m is not None and m["x"] >= 0 and m["y"] >= 0 and m["x"] + m["width"] <= breite + 0.5
                          and m["y"] + m["height"] <= hoehe + 0.5, f"{breite}: das Menue ragt hinaus: {m}")
                # Ein uebersehenes Wort nachtraeglich maskieren, ueber die Suche.
                rechts("Rotmilan")
                s_.fill("#kontext-suche", "FULLNAME")
                s_.press("#kontext-suche", "Enter")
                m_ = s_.evaluate("() => [z.antwort.maskiert, z.antwort.woerterbuch]")
                check("[FULLNAME_1]" in m_[0] and "Rotmilan" not in m_[0] and m_[1].get("[FULLNAME_1]") == "Rotmilan",
                      f"{breite}: nachmaskieren: {m_}")
                # Den Typ wechseln, dann die Maske entfernen.
                rechts("FULLNAME_1")
                s_.fill("#kontext-suche", "gibtsnicht")
                check(s_.locator("#kontext .keintreffer").count() == 1, f"{breite}: die leere Suche sagt nichts")
                s_.fill("#kontext-suche", "")
                kopf = s_.locator("#kontext .gruppenkopf").last
                offen_vorher = kopf.get_attribute("aria-expanded")
                kopf.click()
                check(s_.locator("#kontext .gruppenkopf").last.get_attribute("aria-expanded") != offen_vorher,
                      f"{breite}: die Rubrik klappt nicht")
                s_.fill("#kontext-suche", "HEALTHCARE_ORG")
                s_.press("#kontext-suche", "Enter")
                m_ = s_.evaluate("() => z.antwort.maskiert")
                check("[HEALTHCARE_ORG_1]" in m_ and "FULLNAME" not in m_, f"{breite}: Typ wechseln: {m_}")
                rechts("EMAIL_1")
                s_.click("#kontext button.entfernen")
                m_ = s_.evaluate("() => [z.antwort.maskiert, z.antwort.woerterbuch]")
                check(mail in m_[0] and "[EMAIL_1]" not in m_[1], f"{breite}: entfernen: {m_}")
                check(s_.locator("#kontext").is_hidden(), f"{breite}: das Menue bleibt offen")
                s_.close()
            if len(failures) == vor:
                print("   OK   ablegen, nachmaskieren, Typ wechseln, entfernen, am PC und im schmalen Fenster")

            print("\n2. Fuer Vorleseprogramme und schwache Augen: Namen, Alternativtexte, Kontrast (seit 3.5.0)")
            vor = len(failures)
            gemessen = 0
            for breite, farbe in ((320, "light"), (390, "light"), (1400, "light"), (1400, "dark")):
                k_ = mit_namen(browser.new_context(viewport={"width": breite, "height": 900}, color_scheme=farbe,
                                                  locale="de-CH" if breite < 400 else "en-US"))
                s_ = k_.new_page()
                s_.goto(adresse)
                bereit(s_)
                def pruefe(wo, s_=s_, breite=breite, farbe=farbe):
                    global gemessen
                    s_.wait_for_timeout(300)  # die Einblendungen
                    befund, zahl = s_.evaluate(BEDIENBAR)
                    gemessen += zahl
                    check(not befund, f"{breite} {farbe}, {wo}: {befund[:5]}")
                willkommen_zu(s_)
                pruefe("leer")
                s_.fill("#orig", f"Post an {mail}, 24.12.2026.")
                s_.click("#knopf-maskieren")
                s_.wait_for_function("() => !z.laeuft && z.antwort", timeout=20000)
                s_.evaluate("() => { for (const k of ['willkommen', 'frage']) document.getElementById(k).hidden = true; }")
                pruefe("maskiert")
                s_.evaluate("() => { passwortFrage(t().vokPasswort); }")
                pruefe("Passwortfrage")
                s_.click("#frage-nein")
                s_.hover("#knopf-einstellungen")
                pruefe("Zeiger auf einem Symbolknopf")
                s_.click("#knopf-einstellungen")
                pruefe("Einstellungen")
                s_.keyboard.press("Escape")
                s_.evaluate("() => burgerAuf(true)")
                pruefe("Menue")
                s_.locator("#burgermenu button", has_text=s_.evaluate("() => t().mHilfe")).first.click()
                pruefe("Hilfe")
                k_.close()
            check(gemessen > 1000, f"nur {gemessen} Texte gemessen")
            if len(failures) == vor:
                print(f"   OK   {gemessen} Texte in sieben Zustaenden, schmal und breit, hell und dunkel")

            print("\n3. Das Vokabular mit Passwort sichern und wieder oeffnen (seit 3.5.0)")
            vor = len(failures)
            geheim = "Rotmilan über Thun"
            def fertig_maskiert():
                neu = mit_namen(browser.new_page(viewport={"width": 1400, "height": 900}))
                neu.goto(adresse)
                bereit(neu)
                willkommen_zu(neu)
                neu.fill("#orig", f"Post an {mail}, 24.12.2026.")
                neu.click("#knopf-maskieren")
                neu.wait_for_function("() => !z.laeuft && z.antwort", timeout=20000)
                neu.evaluate("() => { for (const k of ['willkommen', 'frage']) document.getElementById(k).hidden = true; }")
                return neu
            def antworte(blatt, schluessel, wert):
                """Auf genau diese Frage warten, dann antworten (`None`: abbrechen)."""
                blatt.wait_for_function("""(k) => !document.getElementById("frage").hidden
                    && document.getElementById("frage-text").textContent.startsWith(t()[k].split("\\n")[0].split("{}")[0])""",
                    arg=schluessel, timeout=15000)
                check(blatt.get_attribute("#frage-eingabe", "type") == "password", f"{schluessel}: das Passwort steht lesbar da")
                if wert is None:
                    blatt.click("#frage-nein")
                    return
                blatt.fill("#frage-eingabe", wert)
                blatt.click("#frage-ja")
            s_ = fertig_maskiert()
            s_.click("#knopf-vok-herunter")
            antworte(s_, "vokPasswort", "zu kurz")
            antworte(s_, "vokPasswortKurz", geheim)
            antworte(s_, "vokPasswortNochmals", geheim + "x")
            antworte(s_, "vokPasswortUngleich", geheim)
            with s_.expect_download() as lad:
                antworte(s_, "vokPasswortNochmals", geheim)
            check("verschluesselt" in lad.value.suggested_filename, f"Dateiname: {lad.value.suggested_filename}")
            roh = Path(lad.value.path()).read_text(encoding="utf-8")
            check(mail not in roh and "EMAIL" not in roh and geheim not in roh and "eintraege" not in roh,
                  "die Datei verraet etwas ueber den Inhalt")
            # Gekuerzt oder verschluesselter Unsinn: «beschaedigt», keine endlose Passwortfrage.
            befund = s_.evaluate("""async ([roh, geheim]) => {
                const o = JSON.parse(roh), kurz = { ...o, salz: o.salz.slice(0, 8) }, leer = { ...o, daten: "AAAA" };
                const aus = [];
                for (const x of [kurz, leer, { ...o, nonce: "A" }]) {
                  aus.push(await Promise.race([vokabularOeffnen(x), new Promise((r) => setTimeout(() => r("fragt"), 1500))]));
                }
                const ohne = await vokabularVerschluesseln(undefined, geheim);     // entschluesselt: kein JSON
                const inhalt = await vokabularEntschluesseln(ohne, geheim);
                return [aus, inhalt && typeof inhalt, inhalt && inhalt.maschera === undefined]; }""", [roh, geheim])
            check(befund == [[None, None, None], "object", True], f"kaputte Vokabulardatei: {befund}")
            # Ohne Passwort: die alte Warnung, dann im Klartext.
            s_.click("#knopf-vok-herunter")
            antworte(s_, "vokPasswort", "")
            s_.wait_for_function("() => document.getElementById('frage-feld').hidden")
            with s_.expect_download() as lad:
                s_.click("#frage-ja")
            offen = Path(lad.value.path()).read_text(encoding="utf-8")
            check("klartext" in lad.value.suggested_filename and mail in offen, "ohne Passwort fehlt der Klartext")
            # Abbrechen sichert nichts und fragt nicht weiter.
            s_.click("#knopf-vok-herunter")
            antworte(s_, "vokPasswort", None)
            s_.wait_for_timeout(200)
            check(s_.locator("#frage").is_hidden(), "nach dem Abbrechen steht noch eine Frage da")
            s_.close()

            def lade(text):
                blatt = mit_namen(browser.new_page(viewport={"width": 1400, "height": 900}))
                blatt.goto(adresse)
                bereit(blatt)
                willkommen_zu(blatt)
                blatt.set_input_files("#vok-datei", {"name": "v.json", "mimeType": "application/json", "buffer": text.encode()})
                return blatt
            s_ = lade(roh)
            antworte(s_, "vokPasswortFrage", "falsches Passwort")
            # Dasselbe «ü» in zwei Zeichen, wie es der Mac schreibt.
            antworte(s_, "vokPasswortFalsch", geheim.replace("ü", "u\u0308"))
            s_.wait_for_function("(m) => z.antwort && z.antwort.woerterbuch['[EMAIL_1]'] === m", arg=mail, timeout=15000)
            s_.close()
            # Ein veraendertes Zeichen: GCM merkt es, nichts wird eingelesen.
            kaputt = json.loads(roh)
            kaputt["daten"] = ("B" if kaputt["daten"][0] == "A" else "A") + kaputt["daten"][1:]
            s_ = lade(json.dumps(kaputt))
            antworte(s_, "vokPasswortFrage", geheim)
            antworte(s_, "vokPasswortFalsch", None)
            s_.wait_for_timeout(200)
            check(s_.evaluate("() => !z.antwort"), "eine veraenderte Datei wurde eingelesen")
            s_.close()
            for was, falsch in (("fremde Fassung", {"fassung": 9}), ("Salz ist eine Zahl", {"salz": 7}),
                                ("Daten sind kein Base64", {"daten": "<b>"})):
                s_ = lade(json.dumps({**json.loads(roh), **falsch}))
                s_.wait_for_function("() => document.getElementById('meldung-vok').textContent.length > 5", timeout=5000)
                check(s_.locator("#frage").is_hidden() and s_.evaluate("() => !z.antwort"), f"{was}: nicht abgewiesen")
                s_.close()
            if len(failures) == vor:
                print("   OK   kurz, ungleich, falsch, veraendert, ohne Passwort, abgebrochen: jedes Mal richtig")

            print("\n4. Ueberschriften und der Sprung zum Text, ohne Maus (seit 3.5.0)")
            vor = len(failures)
            s_ = mit_namen(browser.new_page(viewport={"width": 1400, "height": 900}))
            s_.goto(adresse)
            bereit(s_)
            willkommen_zu(s_)
            kopf = s_.evaluate("() => [document.querySelectorAll('h1').length, [...document.querySelectorAll('h2.bereich-titel')].filter((h) => h.offsetParent).map((h) => h.textContent)]")
            check(kopf[0] == 1 and len(kopf[1]) >= 2 and all(kopf[1]), f"Ueberschriften der Hauptansicht: {kopf}")
            lage = "() => { const r = document.getElementById('sprung').getBoundingClientRect(); return r.bottom > 0 && r.top >= 0; }"
            check(not s_.evaluate(lage), "der Sprunglink steht dauernd da")
            # Beim Oeffnen steht der Zeiger im Textfeld; rueckwaerts kommt man zum Anfang der Seite.
            check(s_.evaluate("() => document.activeElement.id") == "orig", "der Zeiger steht beim Oeffnen nicht im Textfeld")
            for _ in range(60):
                s_.keyboard.press("Shift+Tab")
                if s_.evaluate("() => document.activeElement.id") == "sprung":
                    break
            check(s_.evaluate(lage) and s_.inner_text("#sprung") == s_.evaluate("() => t().sprung"), "der Sprunglink erscheint nicht")
            s_.keyboard.press("Enter")
            check(s_.evaluate("() => document.activeElement.id") == "orig", "der Sprunglink fuehrt nicht ins Textfeld")
            s_.close()
            if len(failures) == vor:
                print("   OK   eine Hauptueberschrift, ein Titel je Kachel, Sprung ins Textfeld")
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
print("Bedienung in Ordnung.")
