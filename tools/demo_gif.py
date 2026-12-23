#!/usr/bin/env python3
"""Ein kurzes Demo-GIF fuer das README: Beispiel, Maskieren, Antwort, Ruecktausch.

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
BILDER_JE_SEKUNDE = 8  # bei 5 springt der Mauszeiger sichtbar
BREITE_VIDEO = 1440


def pause(seite, ms: int) -> None:
    seite.wait_for_timeout(ms)


def vorfuehren(seite, sprache: str) -> None:
    """Der Ablauf, mit Pausen, damit man ihm folgen kann."""
    sb.sprache_waehlen(seite, sprache)
    seite.wait_for_selector("#knopf-beispiel:not([disabled])")
    pause(seite, 900)
    klick(seite, "#knopf-beispiel")
    pause(seite, 1500)
    klick(seite, "#knopf-maskieren")
    seite.wait_for_selector("#knopf-uebernahme:not([disabled])",
                            timeout=180_000)
    seite.wait_for_selector("#legende > *", state="attached")
    pause(seite, 2600)
    klick(seite, "#knopf-uebernahme")
    seite.wait_for_selector("#prompt", state="visible")
    pause(seite, 700)
    klick(seite, "#knopf-vorlagen")
    pause(seite, 600)
    klick(seite, "#vorlagen-liste button.waehlen")
    seite.wait_for_selector("#knopf-senden:not([disabled])")
    pause(seite, 1400)
    ki_fenster(seite, sprache)
    # Zurueck in MASCHERA: die Antwort per Rechtsklick einfuegen.
    zeige_klick(seite, "#antwort04", rechts=True)
    seite.evaluate("(m) => window.__zeiger.menue(m, 2)", MENUE[sprache])
    seite.fill("#antwort04", sb.ANTWORT[sprache])
    seite.wait_for_selector("#knopf-einpflegen04:not([disabled])")
    pause(seite, 1300)
    klick(seite, "#knopf-einpflegen04")
    seite.wait_for_selector("#knopf-final-kopieren:not([disabled])",
                            timeout=60_000)
    seite.wait_for_selector(".blitz", state="detached")
    pause(seite, 3000)
    vokabular_zeigen(seite)


# Zum Schluss das Vokabular (Meldung 21.12.2026): zurueck zu «Maskieren»,
# Rechtsklick auf einen Eintrag, anderen Typ waehlen, dann einen Eintrag
# loeschen. Gezeigt an der Unterschrift (Vorname als ganzer Name) und an der
# Antwortfrist (kein Personendatum).
def vok_zeile(ph: str) -> str:
    return f"#bvok table.vokabular tbody tr:has(span.ph:text-is('[{ph}]'))"


def vokabular_zeigen(seite) -> None:
    klick(seite, "#ansicht-maske")
    seite.wait_for_selector("#bvok table.vokabular tbody tr", state="visible")
    pause(seite, 1500)
    zeile = vok_zeile("GIVENNAME_2")
    seite.locator(zeile).first.scroll_into_view_if_needed()
    zeige_klick(seite, f"{zeile} td:first-child span.ph", rechts=True)
    seite.locator(f"{zeile} td:first-child span.ph").first.click(button="right")
    seite.wait_for_selector("#kontext button.tagwahl", state="visible")
    pause(seite, 1200)
    klick(seite, "#kontext button.tagwahl:has-text('FULLNAME')")
    pause(seite, 2200)
    zeile = vok_zeile("DATE_2")
    seite.locator(zeile).first.scroll_into_view_if_needed()
    pause(seite, 600)
    klick(seite, f"{zeile} button.vok-weg")
    # Weg vom naechsten Loeschknopf: sonst steht er rot unter dem Zeiger.
    x, y = mitte(seite, "#b02")
    seite.mouse.move(x, y)
    seite.evaluate("([x, y]) => window.__zeiger.bewege(x, y)", [x, y])
    pause(seite, 3500)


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
    padding: "12px 14px", minHeight: "54px", maxHeight: "120px",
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
  await warte(900);
  await zuElement(senden);
  await zg.klick(false);
  senden.style.transform = "scale(.88)";
  await warte(180);
  eingabe.firstChild.textContent = platzhalter;
  eingabe.style.color = f.blass;
  senden.style.opacity = ".35";
  senden.style.transform = "none";
  const frage = el("div", {alignSelf: "flex-end", maxWidth: "75%",
    maxHeight: "150px", overflow: "hidden", background: f.blase,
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


def ki_fenster(seite, sprache: str) -> None:
    """Kopieren und Dienst oeffnen, im Dienst einfuegen, Antwort kopieren."""
    seite.evaluate("window.open = () => null")
    klick(seite, "#knopf-senden")
    pause(seite, 900)
    gesendet = seite.evaluate(
        "typeof ausgehend === 'function' ? ausgehend() : "
        "document.querySelector('#prompt').value")
    seite.evaluate(KI_SKRIPT, [gesendet, sb.ANTWORT[sprache],
                               list(KI_TEXTE[sprache]), MENUE[sprache]])
    pause(seite, 400)


def zu_gif(video: Path, ziel: Path) -> None:
    filter_ = (f"fps={BILDER_JE_SEKUNDE},scale={BREITE_GIF}:-1:flags=lanczos,"
               "split[a][b];[a]palettegen=stats_mode=diff[p];"
               "[b][p]paletteuse=dither=none:diff_mode=rectangle")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video),
                    "-vf", filter_, "-loop", "0", str(ziel)], check=True)


def zu_mp4(video: Path, ziel: Path) -> None:
    filter_ = f"fps=25,scale={BREITE_VIDEO}:-2:flags=lanczos,format=yuv420p"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video),
                    "-vf", filter_, "-c:v", "libx264", "-preset", "slow",
                    "-crf", "26", "-movflags", "+faststart", "-an",
                    str(ziel)], check=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", default="runs/ch-v74b")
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
                    # Ein Durchgang ohne Aufnahme waermt das Modell an, sonst
                    # steht das GIF beim ersten Maskieren sekundenlang still.
                    warm = sb.kontext_neu(browser, viewport=FENSTER)
                    w = warm.new_page()
                    w.goto(adresse)
                    sb.ablauf(w, sprache, "maskiert")
                    warm.close()
                    for zusatz, schema in themen:
                        ordner = Path(filme) / f"{sprache}{zusatz}"
                        kontext = sb.kontext_neu(
                            browser, viewport=FENSTER, color_scheme=schema,
                            record_video_dir=str(ordner),
                            record_video_size=FENSTER)
                        kontext.add_init_script(ZEIGER_SKRIPT)
                        seite = kontext.new_page()
                        seite.goto(adresse)
                        vorfuehren(seite, sprache)
                        video = Path(seite.video.path())
                        kontext.close()
                        if args.webseite:
                            aus = ziel / sprache / f"ablauf{zusatz}.mp4"
                            aus.parent.mkdir(parents=True, exist_ok=True)
                            zu_mp4(video, aus)
                        else:
                            # Ueber das MP4: die rohe Aufnahme rauscht, das
                            # GIF wurde daraus fast doppelt so gross.
                            zwischen = Path(filme) / f"{sprache}.mp4"
                            zu_mp4(video, zwischen)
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
