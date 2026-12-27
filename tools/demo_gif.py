#!/usr/bin/env python3
"""Ein kurzes Demo-GIF fuer das README: Word-Datei hinein, Maskieren, Vokabular
aendern, Word heraus, dann mit KI weiter und zurueck; am Ende steht das Bild
wieder am Anfang (Ansage 26.12.2026).

    python3 tools/demo_gif.py                 # de und en nach docs/bilder/
    python3 tools/demo_gif.py --sprachen en
    python3 tools/demo_gif.py --webseite      # Video fuer www.maschera.ch

Mit `--webseite` entsteht statt des GIFs ein MP4 je Sprache und Thema:
`site/bilder/<sprache>/ablauf[-dunkel].mp4`, alle vier Sprachen, hell und
dunkel. Ein Video ist rund zehnmal kleiner als dasselbe GIF.

Derselbe Aufbau wie `tools/schirmbilder.py`: LEERE Konfiguration
(`XDG_CONFIG_HOME` zeigt in einen temporaeren Ordner), das erfundene Beispiel
der App, die erfundene Vorlage und Antwort von dort. Kein Name, keine Regel
und kein Dienst des Entwicklers kommt ins Bild.

Playwright nimmt ein Video auf, ffmpeg macht daraus ein GIF mit eigener
Palette. Ergebnis: `docs/bilder/demo-<sprache>.gif`, 840 Pixel breit.
Braucht Playwright mit Chromium, ffmpeg, LibreOffice, pdftoppm und das Modell.
"""
from __future__ import annotations

import argparse
import base64
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))

import schirmbilder as sb  # noqa: E402

FENSTER = {"width": 1440, "height": 850}
BREITE_GIF = 840
BILDER_JE_SEKUNDE = 8  # bei 5 springt der Mauszeiger sichtbar
BREITE_VIDEO = 1440


def pause(seite, ms: int) -> None:
    seite.wait_for_timeout(ms)


NAME = {"de": "Brief.docx", "fr": "Lettre.docx", "it": "Lettera.docx", "en": "Letter.docx"}
ORDNER = {"de": "Dokumente", "fr": "Documents", "it": "Documenti", "en": "Documents"}
ODER = {"de": "Oder direkt mit KI fortfahren", "fr": "Ou continuer directement avec l’IA",
        "it": "Oppure continuare direttamente con l’IA", "en": "Or continue directly with AI"}
RUHE = (1100, 620)                      # hier beginnt und endet der Zeiger


def word_datei(text: str) -> bytes:
    """Der Beispielbrief der App als Word-Datei."""
    from html import escape
    from io import BytesIO
    from zipfile import ZIP_DEFLATED, ZipFile
    w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
    absaetze = "".join(
        '<w:p><w:pPr><w:spacing w:after="0" w:line="300" w:lineRule="auto"/></w:pPr><w:r><w:rPr>'
        '<w:rFonts w:ascii="Liberation Sans" w:hAnsi="Liberation Sans"/><w:sz w:val="24"/></w:rPr>'
        f'<w:t xml:space="preserve">{escape(z)}</w:t></w:r></w:p>' for z in text.split("\n"))
    teile = {
        "[Content_Types].xml": '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument'
        '.wordprocessingml.document.main+xml"/></Types>',
        "_rels/.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f'<Relationship Id="r1" Type="{rel}" Target="word/document.xml"/></Relationships>',
        "word/document.xml": f'<w:document xmlns:w="{w}"><w:body>{absaetze}<w:sectPr>'
        '<w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1300" w:right="1300" w:bottom="1300" w:left="1300"/>'
        "</w:sectPr></w:body></w:document>"}
    puffer = BytesIO()
    with ZipFile(puffer, "w", ZIP_DEFLATED) as z:
        for name, inhalt in teile.items():
            z.writestr(name, inhalt)
    return puffer.getvalue()


def seite_als_bild(datei: Path, ordner: Path) -> str:
    """Die erste Seite der heruntergeladenen Datei, von LibreOffice gezeichnet:
    im Film steht das echte Ergebnis, kein nachgebautes."""
    subprocess.run(["soffice", f"-env:UserInstallation=file://{ordner}/lo", "--headless",
                    "--convert-to", "pdf", "--outdir", str(ordner), str(datei)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    subprocess.run(["pdftoppm", "-png", "-r", "130", "-f", "1", "-l", "1", "-singlefile",
                    str(datei.with_suffix(".pdf")), str(ordner / "seite")], check=True)
    return base64.b64encode((ordner / "seite.png").read_bytes()).decode()


def vok_zeile(ph: str) -> str:
    return f"#bvok table.vokabular tbody tr:has(span.ph:text-is('[{ph}]'))"


def maskiert_warten(seite) -> None:
    seite.wait_for_selector("#knopf-uebernahme:not([disabled])", timeout=180_000)
    seite.wait_for_selector("#legende > *", state="attached")


def vorbereiten(seite, sprache: str, ordner: Path) -> dict:
    """Derselbe Weg ohne Aufnahme: waermt das Modell an, holt den Beispieltext
    und das Bild der maskierten Word-Datei."""
    sb.sprache_waehlen(seite, sprache)
    seite.click("#knopf-beispiel")
    text = seite.input_value("#orig")
    datei = word_datei(text)
    seite.reload()
    sb.sprache_waehlen(seite, sprache)
    # Aus dem Speicher: eine Datei auf der Platte kommt beim zweiten Versand
    # leer an, sobald Playwright Anfragen abfaengt (`kontext_neu`).
    seite.set_input_files("#datei", {"name": NAME[sprache], "buffer": datei, "mimeType":
                          "application/vnd.openxmlformats-officedocument.wordprocessingml.document"})
    seite.wait_for_selector("#knopf-maskieren:not([disabled])")
    seite.click("#knopf-maskieren")
    maskiert_warten(seite)
    frist = seite.locator(f"{vok_zeile('DATE_2')} input").first.input_value()
    seite.locator(f"{vok_zeile('DATE_2')} button.vok-weg").first.click()
    with seite.expect_download(timeout=60_000) as lad:
        seite.locator("#knopf-dok-tags").click()
    name = lad.value.suggested_filename
    heraus = ordner / name
    lad.value.save_as(heraus)
    return {"datei": base64.b64encode(datei).decode(), "maskiert": name,
            "bild": seite_als_bild(heraus, ordner),
            # Die Frist ist nicht mehr maskiert; die Antwort nennt sie im Klartext.
            "antwort": sb.ANTWORT[sprache].replace("[DATE_2]", frist)}


def vorfuehren(seite, sprache: str, vorrat: dict) -> None:
    """Der Ablauf, mit Pausen, damit man ihm folgen kann. Erstes und letztes
    Bild sind gleich: die leere Ansicht, der Zeiger an `RUHE`."""
    pause(seite, 700)
    # 1. Eine Word-Datei hineinziehen
    seite.evaluate(ZIEH_SKRIPT, [vorrat["datei"], NAME[sprache], ORDNER[sprache]])
    seite.wait_for_selector("#knopf-maskieren:not([disabled])")
    pause(seite, 1300)
    # 2. Maskieren
    klick(seite, "#knopf-maskieren")
    maskiert_warten(seite)
    pause(seite, 2200)
    # 3. Im Vokabular die Antwortfrist streichen: kein Personendatum
    zeile = vok_zeile("DATE_2")
    seite.locator(zeile).first.scroll_into_view_if_needed()
    klick(seite, f"{zeile} button.vok-weg")
    # Weg vom naechsten Loeschknopf: sonst steht er rot unter dem Zeiger.
    x, y = mitte(seite, "#maskiert")
    seite.mouse.move(x, y)
    seite.evaluate("([x, y]) => window.__zeiger.bewege(x, y)", [x, y])
    pause(seite, 1500)
    # 4. Als Word mit Platzhaltern herunterladen, ansehen, schliessen
    with seite.expect_download(timeout=60_000):
        klick(seite, "#knopf-dok-tags")
    pause(seite, 700)
    seite.evaluate(WORD_SKRIPT, [vorrat["bild"], vorrat["maskiert"]])
    # 5. und 6. Oder direkt mit KI weiter
    seite.evaluate(ODER_SKRIPT, ODER[sprache])
    klick(seite, "#knopf-uebernahme")
    seite.wait_for_selector("#prompt", state="visible")
    pause(seite, 700)
    klick(seite, "#knopf-vorlagen")
    pause(seite, 600)
    klick(seite, "#vorlagen-liste button.waehlen")
    seite.wait_for_selector("#knopf-senden:not([disabled])")
    pause(seite, 1200)
    ki_fenster(seite, sprache, vorrat["antwort"])
    zeige_klick(seite, "#antwort04", rechts=True)
    seite.evaluate("(m) => window.__zeiger.menue(m, 2)", MENUE[sprache])
    seite.fill("#antwort04", vorrat["antwort"])
    seite.wait_for_selector("#knopf-einpflegen04:not([disabled])")
    pause(seite, 1300)
    klick(seite, "#knopf-einpflegen04")
    seite.wait_for_selector("#knopf-final-kopieren:not([disabled])", timeout=60_000)
    seite.wait_for_selector(".blitz", state="detached")
    pause(seite, 2600)
    # 7. Den fertigen Text kopieren, dann «Neu»: der Film beginnt von vorn
    klick(seite, "#knopf-final-kopieren")
    pause(seite, 1500)
    klick(seite, "#knopf-neu-oben" if seite.locator("#knopf-neu-oben").is_visible() else "#knopf-neu")
    ja = seite.locator("#frage-ja")
    if ja.is_visible():
        pause(seite, 700)
        klick(seite, "#frage-ja")
    seite.wait_for_selector("#knopf-maskieren[disabled]", state="visible")
    seite.evaluate("() => document.activeElement.blur()")
    seite.mouse.move(*RUHE)
    seite.evaluate("([x, y]) => window.__zeiger.bewege(x, y)", list(RUHE))
    pause(seite, 900)


# Gemeinsames der drei Einblendungen: Farben, Bauhelfer, ein schlichtes Fenster.
# Bewusst keine Nachbildung von Word oder einem Dateimanager.
FENSTER_JS = r"""
  const zg = window.__zeiger;
  const warte = (ms) => new Promise((r) => setTimeout(r, ms));
  const dunkel = matchMedia("(prefers-color-scheme: dark)").matches;
  const f = dunkel
    ? {grund: "#1f1f1d", leiste: "#2b2b28", rand: "#44443f", text: "#ecebe6", blass: "#9a9890", tisch: "#161615"}
    : {grund: "#ffffff", leiste: "#efefec", rand: "#d6d5cf", text: "#1d1d1b", blass: "#76746c", tisch: "#dddcd6"};
  const el = (tag, stil, text) => {
    const e = document.createElement(tag);
    Object.assign(e.style, stil);
    if (text !== undefined) e.textContent = text;
    return e;
  };
  const kreuz = (farbe) => {
    const ns = "http://www.w3.org/2000/svg", s = document.createElementNS(ns, "svg"), p = document.createElementNS(ns, "path");
    s.setAttribute("viewBox", "0 0 12 12"); s.setAttribute("width", "13"); s.setAttribute("height", "13");
    p.setAttribute("d", "M2 2l8 8M10 2l-8 8"); p.setAttribute("stroke", farbe); p.setAttribute("stroke-width", "1.6");
    s.append(p);
    return s;
  };
  const fenster = (titel, stil) => {
    const w = el("div", {position: "fixed", zIndex: "99999", background: f.grund, color: f.text,
      border: `1px solid ${f.rand}`, borderRadius: "10px", boxShadow: "0 24px 70px rgba(0,0,0,.35)",
      overflow: "hidden", display: "flex", flexDirection: "column", opacity: "0", transform: "scale(.96)",
      transition: "opacity .3s, transform .3s", font: "14px/1.4 'IBM Plex Sans', system-ui, sans-serif", ...stil});
    const l = el("div", {display: "flex", alignItems: "center", justifyContent: "space-between",
      padding: "9px 10px 9px 16px", background: f.leiste, borderBottom: `1px solid ${f.rand}`});
    const zu = el("span", {padding: "5px 9px", borderRadius: "6px", display: "flex"});
    zu.append(kreuz(f.text));
    l.append(el("span", {fontWeight: "600"}, titel), zu);
    w.append(l);
    document.body.append(w);
    return {w, zu, auf: async () => { await warte(40); w.style.opacity = "1"; w.style.transform = "none"; await warte(350); },
      ab: async () => { w.style.opacity = "0"; w.style.transform = "scale(.96)"; await warte(330); w.remove(); }};
  };
  const symbol = (name) => {
    const b = el("div", {width: "104px", display: "flex", flexDirection: "column", alignItems: "center", gap: "6px"});
    const blatt = el("div", {width: "46px", height: "58px", background: "#fff", border: "1px solid #b9c6da",
      borderRadius: "4px", boxShadow: "0 1px 4px rgba(0,0,0,.2)", display: "flex", alignItems: "center",
      justifyContent: "center", color: "#fff"});
    blatt.append(el("span", {background: "#2b5797", borderRadius: "3px", padding: "3px 6px", font: "700 12px/1 'IBM Plex Sans', sans-serif"}, "DOCX"));
    b.append(blatt, el("span", {font: "13px/1.2 'IBM Plex Sans', sans-serif", color: f.text}, name));
    return b;
  };
  const zu = async (e) => { const r = e.getBoundingClientRect(); await zg.bewege(r.left + r.width / 2, r.top + r.height / 2); };
"""

ZIEH_SKRIPT = "async ([daten, name, ordner]) => {" + FENSTER_JS + r"""
  const d = fenster(ordner, {left: "700px", top: "300px", width: "430px", height: "250px"});
  const s = symbol(name);
  Object.assign(s.style, {margin: "26px"});
  d.w.append(s);
  await d.auf();
  await warte(350);
  await zu(s.firstChild);
  await zg.klick(false);
  // Ein Abbild der Datei haengt am Zeiger.
  const zug = symbol(name);
  Object.assign(zug.style, {position: "fixed", left: "0", top: "0", zIndex: "2147483640", pointerEvents: "none", opacity: ".9",
    transform: `translate(${zg.x - 52}px,${zg.y - 29}px)`});
  document.body.append(zug);
  const dt = new DataTransfer();
  dt.items.add(new File([Uint8Array.from(atob(daten), (c) => c.charCodeAt(0))], name,
    {type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}));
  const los = (ziel, art) => ziel.dispatchEvent(new DragEvent(art, {bubbles: true, cancelable: true, dataTransfer: dt,
    clientX: zg.x, clientY: zg.y}));
  const nach = async (x, y) => {
    const ms = Math.round(Math.min(950, Math.max(380, Math.hypot(x - zg.x, y - zg.y) * 0.9)));
    zug.style.transition = `transform ${ms}ms cubic-bezier(.45,.05,.25,1)`;
    zug.style.transform = `translate(${x - 52}px,${y - 29}px)`;
    await zg.bewege(x, y);
  };
  los(document.getElementById("b02"), "dragover");
  const feld = document.getElementById("b01").getBoundingClientRect();
  await nach(feld.left + feld.width / 2, feld.top + feld.height / 2);
  const gross = document.getElementById("ablage-gross");
  const ziel = gross.hidden || !gross.offsetParent ? document.getElementById("ablage") : gross;
  los(ziel, "dragover");
  await warte(650);
  zug.remove();
  los(ziel, "drop");
  await d.ab();
}"""

WORD_SKRIPT = "async ([bild, name]) => {" + FENSTER_JS + r"""
  const d = fenster(name, {left: "20%", top: "6%", width: "60%", height: "88%"});
  const tisch = el("div", {flex: "1", overflow: "hidden", background: f.tisch, display: "flex", justifyContent: "center", paddingTop: "18px"});
  // Als Zeichenflaeche: Bilder aus `data:` verbietet die Seite sich selbst.
  const punkte = await createImageBitmap(new Blob([Uint8Array.from(atob(bild), (c) => c.charCodeAt(0))]));
  const i = el("canvas", {width: "760px", height: "fit-content", boxShadow: "0 2px 12px rgba(0,0,0,.3)"});
  i.width = punkte.width;
  i.height = punkte.height;
  i.getContext("2d").drawImage(punkte, 0, 0);
  tisch.append(i);
  d.w.append(tisch);
  await d.auf();
  await warte(3200);
  await zu(d.zu);
  d.zu.style.background = "#d64541";
  await zg.klick(false);
  await d.ab();
}"""

ODER_SKRIPT = "async (text) => {" + FENSTER_JS + r"""
  const r = document.getElementById("knopf-uebernahme").getBoundingClientRect();
  const b = el("div", {position: "fixed", right: (innerWidth - r.right) + "px", bottom: (innerHeight - r.top + 14) + "px", zIndex: "99999",
    background: f.text, color: f.grund, padding: "14px 20px", borderRadius: "10px", boxShadow: "0 12px 34px rgba(0,0,0,.35)",
    font: "600 19px/1.3 'IBM Plex Sans', system-ui, sans-serif", opacity: "0", transition: "opacity .3s"}, text);
  document.body.append(b);
  await warte(40);
  b.style.opacity = "1";
  await warte(1900);
  b.style.opacity = "0";
  await warte(320);
  b.remove();
}"""


# Ein sichtbarer Mauszeiger: die Aufnahme von Playwright zeigt keinen. Er
# gleitet zu jedem Ziel; ein Klick zeigt einen Kreis, ein Rechtsklick einen
# blauen Kreis und das Kontextmenue. Alles nur im Bild, `pointer-events: none`.
MENUE = {
    "de": [["Ausschneiden", "Strg+X"], ["Kopieren", "Strg+C"],
           ["Einfügen", "Strg+V"]],
    "fr": [["Couper", "Ctrl+X"], ["Copier", "Ctrl+C"], ["Coller", "Ctrl+V"]],
    "it": [["Taglia", "Ctrl+X"], ["Copia", "Ctrl+C"], ["Incolla", "Ctrl+V"]],
    "en": [["Cut", "Ctrl+X"], ["Copy", "Ctrl+C"], ["Paste", "Ctrl+V"]],
}

ZEIGER_SKRIPT = r"""
(() => {
  if (window.__zeiger) return;
  // Was die App kopiert, fuegt der Film im KI-Fenster ein: Prompt und Text.
  Object.defineProperty(navigator, "clipboard", {value: {
    writeText: async (text) => { window.__kopiert = text; }}});
  const warte = (ms) => new Promise((r) => setTimeout(r, ms));
  const dunkel = () => matchMedia("(prefers-color-scheme: dark)").matches;
  let z = null;
  const bauen = () => {
    if (z) return z;
    z = document.createElement("div");
    Object.assign(z.style, {position: "fixed", left: "0", top: "0",
      width: "30px", height: "30px", zIndex: "2147483647",
      pointerEvents: "none", transform: "translate(1100px,620px)",
      filter: "drop-shadow(0 2px 3px rgba(0,0,0,.45))"});
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 24 30");
    svg.setAttribute("width", "30");
    svg.setAttribute("height", "36");
    svg.style.display = "block";
    svg.style.transformOrigin = "2px 2px";
    const pfad = document.createElementNS(ns, "path");
    pfad.setAttribute("d", "M2 2 L2 23 L7.5 17.8 L11.6 27 L15.6 25.3 L11.6 16.3 L19 16.3 Z");
    pfad.setAttribute("fill", "#111");
    pfad.setAttribute("stroke", "#fff");
    pfad.setAttribute("stroke-width", "1.8");
    pfad.setAttribute("stroke-linejoin", "round");
    svg.append(pfad);
    z.append(svg);
    document.documentElement.append(z);
    return z;
  };
  const kreis = (x, y, farbe) => {
    const k = document.createElement("div");
    Object.assign(k.style, {position: "fixed", left: (x - 22) + "px",
      top: (y - 22) + "px", width: "44px", height: "44px",
      borderRadius: "50%", border: `4px solid ${farbe}`,
      background: farbe.replace(/[\d.]+\)$/, ".22)"),
      zIndex: "2147483646", pointerEvents: "none", boxSizing: "border-box"});
    document.documentElement.append(k);
    k.animate([{transform: "scale(.3)", opacity: 1},
               {transform: "scale(1.5)", opacity: 0}],
              {duration: 650, easing: "ease-out", fill: "forwards"})
      .onfinish = () => k.remove();
  };
  window.__zeiger = {
    x: 1100, y: 620,
    async bewege(x, y) {
      const e = bauen();
      const weg = Math.hypot(x - this.x, y - this.y);
      const ms = Math.round(Math.min(950, Math.max(380, weg * 0.9)));
      e.style.transition = `transform ${ms}ms cubic-bezier(.45,.05,.25,1)`;
      e.style.transform = `translate(${x}px,${y}px)`;
      this.x = x; this.y = y;
      await warte(ms + 60);
    },
    async klick(rechts) {
      const e = bauen();
      kreis(this.x, this.y, rechts ? "rgba(37,99,235,.95)" : "rgba(234,88,12,.95)");
      // Das Eindruecken am Pfeilbild, nicht am Traeger: eine Animation am
      // Traeger stoert dessen Gleitbewegung, der Zeiger zuckte bei jedem Klick.
      e.firstChild.animate([{transform: "scale(1)"}, {transform: "scale(.82)"},
                            {transform: "scale(1)"}], {duration: 220});
      await warte(rechts ? 260 : 320);
    },
    async menue(eintraege, wahl) {
      const d = dunkel();
      const m = document.createElement("div");
      Object.assign(m.style, {position: "fixed", left: (this.x + 4) + "px",
        top: (this.y + 4) + "px", minWidth: "210px", padding: "5px",
        background: d ? "#2a2a28" : "#ffffff", color: d ? "#ecebe6" : "#1d1d1b",
        border: `1px solid ${d ? "#4a4a45" : "#cfcec8"}`, borderRadius: "8px",
        boxShadow: "0 10px 30px rgba(0,0,0,.28)", zIndex: "2147483645",
        font: "14px/1 'IBM Plex Sans', system-ui, sans-serif",
        pointerEvents: "none"});
      const zeilen = eintraege.map(([name, kurz]) => {
        const r = document.createElement("div");
        Object.assign(r.style, {display: "flex", justifyContent: "space-between",
          gap: "28px", padding: "9px 12px", borderRadius: "5px"});
        const a = document.createElement("span"); a.textContent = name;
        const b = document.createElement("span"); b.textContent = kurz;
        b.style.opacity = ".55";
        r.append(a, b);
        m.append(r);
        return r;
      });
      document.documentElement.append(m);
      m.animate([{opacity: 0, transform: "translateY(-4px)"},
                 {opacity: 1, transform: "none"}], {duration: 140});
      await warte(650);
      const ziel = zeilen[wahl].getBoundingClientRect();
      await this.bewege(ziel.left + 34, ziel.top + ziel.height / 2);
      zeilen[wahl].style.background = d ? "#3d5a8a" : "#dbe6fb";
      await warte(350);
      await this.klick(false);
      m.remove();
      await warte(150);
    },
  };
})();
"""


def mitte(seite, wahl: str) -> tuple[float, float]:
    box = seite.locator(wahl).first.bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def zeige_klick(seite, wahl: str, rechts: bool = False) -> None:
    """Den Zeiger zum Ziel fuehren und den Klick anzeigen (ohne zu klicken)."""
    x, y = mitte(seite, wahl)
    seite.evaluate("([x, y]) => window.__zeiger.bewege(x, y)", [x, y])
    seite.evaluate("(r) => window.__zeiger.klick(r)", rechts)


def klick(seite, wahl: str) -> None:
    zeige_klick(seite, wahl)
    seite.locator(wahl).first.click()


# Der Schritt ausserhalb von MASCHERA: «Alles kopieren und … oeffnen» oeffnet
# den KI-Dienst. In der Aufnahme geht kein echtes Fenster auf (kein Netz, kein
# fremder Dienst im Bild); stattdessen legt sich ein schlichtes, neutrales
# Browserfenster ueber die App. Bewusst KEINE Nachbildung der Oberflaeche des
# Dienstes: kein Logo, keine Hausfarben, nur die Adresse.
KI_TEXTE = {
    "de": ("Nachricht schreiben", "Kopieren", "Kopiert"),
    "fr": ("Écrire un message", "Copier", "Copié"),
    "it": ("Scrivi un messaggio", "Copia", "Copiato"),
    "en": ("Write a message", "Copy", "Copied"),
}

KI_SKRIPT = r"""
async ([gesendet, antwort, texte, menue]) => {
  const [platzhalter, kopieren, kopiert] = texte;
  const zg = window.__zeiger;
  const zuElement = async (e, dx, dy) => {
    const r = e.getBoundingClientRect();
    await zg.bewege(r.left + (dx ?? r.width / 2), r.top + (dy ?? r.height / 2));
  };
  const warte = (ms) => new Promise((r) => setTimeout(r, ms));
  const dunkel = matchMedia("(prefers-color-scheme: dark)").matches;
  const f = dunkel
    ? {grund: "#1f1f1d", leiste: "#2b2b28", rand: "#44443f", text: "#ecebe6",
       blass: "#9a9890", blase: "#33332f", knopf: "#ecebe6", knopfText: "#1f1f1d"}
    : {grund: "#ffffff", leiste: "#efefec", rand: "#d6d5cf", text: "#1d1d1b",
       blass: "#76746c", blase: "#f1f0ec", knopf: "#1d1d1b", knopfText: "#ffffff"};
  const el = (tag, stil, text) => {
    const e = document.createElement(tag);
    Object.assign(e.style, stil);
    if (text !== undefined) e.textContent = text;
    return e;
  };
  const schleier = el("div", {position: "fixed", inset: "0", zIndex: "99999",
    background: "rgba(0,0,0,.28)", opacity: "0", transition: "opacity .35s",
    display: "flex", alignItems: "center", justifyContent: "center",
    font: "15px/1.5 'IBM Plex Sans', system-ui, sans-serif"});
  const fenster = el("div", {width: "62%", height: "78%", background: f.grund,
    color: f.text, border: `1px solid ${f.rand}`, borderRadius: "10px",
    boxShadow: "0 24px 70px rgba(0,0,0,.35)", display: "flex",
    flexDirection: "column", overflow: "hidden", transform: "scale(.96)",
    transition: "transform .35s"});
  const leiste = el("div", {display: "flex", alignItems: "center", gap: "8px",
    padding: "10px 14px", background: f.leiste,
    borderBottom: `1px solid ${f.rand}`});
  for (const farbe of ["#e06c5f", "#e3b341", "#5fb760"]) {
    leiste.append(el("span", {width: "12px", height: "12px",
      borderRadius: "50%", background: farbe}));
  }
  leiste.append(el("span", {marginLeft: "14px", flex: "1", padding: "4px 12px",
    borderRadius: "6px", background: f.grund, color: f.blass,
    fontSize: "13px"}, "https://claude.ai/new"));
  const verlauf = el("div", {flex: "1", overflow: "hidden", padding: "22px 28px",
    display: "flex", flexDirection: "column", gap: "16px"});
  const unten = el("div", {padding: "14px 22px 20px"});
  const eingabe = el("div", {border: `1px solid ${f.rand}`, borderRadius: "10px",
    padding: "12px 14px", minHeight: "54px", maxHeight: "270px",
    overflow: "hidden", whiteSpace: "pre-wrap", color: f.blass,
    fontSize: "14px", position: "relative"}, platzhalter);
  const senden = el("span", {position: "absolute", right: "10px", bottom: "10px",
    width: "30px", height: "30px", borderRadius: "8px", background: f.knopf,
    color: f.knopfText, display: "flex", alignItems: "center",
    justifyContent: "center", fontSize: "16px", opacity: ".35"}, "↑");
  eingabe.append(senden);
  unten.append(eingabe);
  fenster.append(leiste, verlauf, unten);
  schleier.append(fenster);
  document.body.append(schleier);
  await warte(50);
  schleier.style.opacity = "1";
  fenster.style.transform = "none";
  await warte(700);
  // Einfuegen per Rechtsklick: der ganze kopierte Text auf einmal.
  await zuElement(eingabe, 120);
  await zg.klick(true);
  await zg.menue(menue, 2);
  eingabe.firstChild.textContent = gesendet;
  eingabe.style.color = f.text;
  senden.style.opacity = "1";
  await warte(1500);
  await zuElement(senden);
  await zg.klick(false);
  senden.style.transform = "scale(.88)";
  await warte(180);
  eingabe.firstChild.textContent = platzhalter;
  eingabe.style.color = f.blass;
  senden.style.opacity = ".35";
  senden.style.transform = "none";
  const frage = el("div", {alignSelf: "flex-end", maxWidth: "75%",
    maxHeight: "190px", flexShrink: "0", overflow: "hidden", background: f.blase,
    borderRadius: "12px", padding: "10px 14px", whiteSpace: "pre-wrap",
    fontSize: "13px", maskImage: "linear-gradient(#000 70%, transparent)",
    WebkitMaskImage: "linear-gradient(#000 70%, transparent)"}, gesendet);
  verlauf.append(frage);
  await warte(700);
  const block = el("div", {display: "flex", flexDirection: "column",
    gap: "10px", maxWidth: "88%"});
  const text = el("div", {whiteSpace: "pre-wrap", fontSize: "14px"}, "");
  block.append(text);
  verlauf.append(block);
  // Die Antwort laeuft ein, wie bei einem KI-Dienst.
  const stuecke = antwort.match(/\S+\s*/g) || [];
  const je = Math.max(1, Math.ceil(stuecke.length / 45));
  for (let i = 0; i < stuecke.length; i += je) {
    text.textContent += stuecke.slice(i, i + je).join("");
    verlauf.scrollTop = verlauf.scrollHeight;
    await warte(60);
  }
  const knopf = el("span", {alignSelf: "flex-start", border: `1px solid ${f.rand}`,
    borderRadius: "6px", padding: "4px 12px", fontSize: "13px",
    color: f.blass}, "⧉ " + kopieren);
  block.append(knopf);
  verlauf.scrollTop = verlauf.scrollHeight;
  await warte(500);
  await zuElement(knopf);
  await zg.klick(false);
  knopf.style.background = f.knopf;
  knopf.style.color = f.knopfText;
  knopf.textContent = "✓ " + kopiert;
  await warte(1300);
  schleier.style.opacity = "0";
  fenster.style.transform = "scale(.96)";
  await warte(450);
  schleier.remove();
}
"""


def ki_fenster(seite, sprache: str, antwort: str) -> None:
    """Kopieren und Dienst oeffnen, im Dienst einfuegen, Antwort kopieren."""
    seite.evaluate("window.open = () => null")
    klick(seite, "#knopf-senden")
    pause(seite, 900)
    gesendet = seite.evaluate("window.__kopiert")
    seite.evaluate(KI_SKRIPT, [gesendet, antwort,
                               list(KI_TEXTE[sprache]), MENUE[sprache]])
    pause(seite, 400)


def zu_gif(video: Path, ziel: Path) -> None:
    filter_ = (f"fps={BILDER_JE_SEKUNDE},scale={BREITE_GIF}:-1:flags=lanczos,"
               "split[a][b];[a]palettegen=stats_mode=diff[p];"
               "[b][p]paletteuse=dither=none:diff_mode=rectangle")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video),
                    "-vf", filter_, "-loop", "0", str(ziel)], check=True)


def zu_mp4(video: Path, ziel: Path, ab: float) -> None:
    """Ohne den Start der App (`ab` Sekunden): sonst springt der Film am Anfang."""
    filter_ = f"fps=25,scale={BREITE_VIDEO}:-2:flags=lanczos,format=yuv420p"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-ss", f"{ab:.2f}",
                    "-vf", filter_, "-c:v", "libx264", "-preset", "slow",
                    "-crf", "26", "-movflags", "+faststart", "-an",
                    str(ziel)], check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", default="runs/ch-v83")
    ap.add_argument("--port", type=int, default=4198)
    ap.add_argument("--sprachen", default="de,en")
    ap.add_argument("--nach", default=None)
    ap.add_argument("--webseite", action="store_true",
                    help="MP4 hell und dunkel nach site/bilder/<sprache>/")
    args = ap.parse_args()
    if args.webseite and args.sprachen == "de,en":
        args.sprachen = "de,fr,it,en"
    if args.nach is None:
        args.nach = str(WURZEL / ("site/bilder" if args.webseite
                                  else "docs/bilder"))
    themen = (("", "light"), ("-dunkel", "dark")) if args.webseite \
        else (("", "light"),)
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
                    warm = sb.kontext_neu(browser, viewport=FENSTER)
                    w = warm.new_page()
                    w.goto(adresse)
                    lager = Path(filme) / f"vorrat-{sprache}"
                    lager.mkdir()
                    vorrat = vorbereiten(w, sprache, lager)
                    warm.close()
                    for zusatz, schema in themen:
                        ordner = Path(filme) / f"{sprache}{zusatz}"
                        kontext = sb.kontext_neu(
                            browser, viewport=FENSTER, color_scheme=schema,
                            record_video_dir=str(ordner),
                            record_video_size=FENSTER)
                        kontext.add_init_script(ZEIGER_SKRIPT)
                        beginn = time.monotonic()
                        seite = kontext.new_page()
                        seite.goto(adresse)
                        sb.sprache_waehlen(seite, sprache)
                        seite.wait_for_selector("#knopf-beispiel:not([disabled])")
                        seite.wait_for_selector("#startbild", state="hidden")
                        seite.evaluate("() => document.activeElement.blur()")
                        seite.mouse.move(*RUHE)
                        seite.evaluate("([x, y]) => window.__zeiger.bewege(x, y)", list(RUHE))
                        pause(seite, 900)
                        ab = time.monotonic() - beginn
                        vorfuehren(seite, sprache, vorrat)
                        video = Path(seite.video.path())
                        kontext.close()
                        if args.webseite:
                            aus = ziel / sprache / f"ablauf{zusatz}.mp4"
                            aus.parent.mkdir(parents=True, exist_ok=True)
                            zu_mp4(video, aus, ab)
                        else:
                            # Ueber das MP4: die rohe Aufnahme rauscht, das
                            # GIF wurde daraus fast doppelt so gross.
                            zwischen = Path(filme) / f"{sprache}.mp4"
                            zu_mp4(video, zwischen, ab)
                            aus = ziel / f"demo-{sprache}.gif"
                            zu_gif(zwischen, aus)
                        print(f"   {aus}: {aus.stat().st_size // 1024} KB")
                browser.close()
        finally:
            dienst.terminate()
            dienst.wait(timeout=30)
    return 0


if __name__ == "__main__":
    sys.exit(main())
