/* MASCHERA, Oberflaeche: Eine Kachel gross zeigen und zurueck.
 */

"use strict";

import { $, el, t, z } from "./grund.js";
import { zeichenSinnbild } from "./sinnbilder.js";
import { fussEinpassenBald } from "./start.js";

/* Eine Kachel vergroessern (seit 2.1, Feedback 21.10.2026): sie legt sich
 * als schwebende Tafel ueber die ganze Seite, um darin besser zu arbeiten.
 * Es bleibt DIESELBE Kachel, nur anders gesetzt (Klasse `.gross`): Text,
 * Einfuegemarke, Rollstand und Horcher bleiben erhalten. Zurueck ueber den
 * Knopf, Escape oder einen Klick auf den Grund.
 */
const GROSS_AUF = ["M15 3h6v6", "M9 21H3v-6", "m21 3-7 7", "m3 21 7-7"];
const GROSS_ZU = ["M4 14h6v6", "M20 10h-6V4", "m14 10 7-7", "m3 21 7-7"];
/* Die Bewegung ist die der Webseite beim Bildschirmfoto: 320 ms, schnell los und stark abbremsend
 * (`cubic-bezier(.2,.7,.2,1)`, wie `site/zoom.js`). Lage vorher und
 * nachher messen und den Rahmen der festen Tafel vom alten Rechteck ins neue
 * laufen lassen. Beim Schliessen umgekehrt, und erst am Ende kehrt sie ins
 * Raster zurueck.
 */
const GROSS_DAUER = 320, GROSS_KURVE = "cubic-bezier(.2,.7,.2,1)";
const UEBERNAHME_DAUER = 650;
const ANLEITUNG_VERZUG = 1000;  // ms nach dem ersten Maskieren
const BLITZ_DAUER = 1600;       // ms, zweimal Aufleuchten des Balkens in 03   // ms, wie die Vokabular-Phase beim Einpflegen
let grossVon = null;
let grossPlatz = null;
function grossBewegung(kachel, von, nach, zurueck) {
  if (typeof kachel.animate !== "function" || !von || !nach) return null;
  // Nur der RAHMEN bewegt sich: Lage, Breite und Hoehe der festen Tafel.
  // Mit `transform: scale` schrumpften Kopf, Knoepfe und Schrift mit, und
  // das ruckelte. So ordnet sich der Inhalt in jedem
  // Bild neu an und behaelt seine Groesse.
  const rahmen = (r) => ({
    left: r.left + "px", top: r.top + "px",
    width: r.width + "px", height: r.height + "px",
    right: "auto", bottom: "auto",
    // Die gemessenen Rechtecke tragen eine Verschiebung aus dem CSS schon
    // in sich (das grosse Vokabular steht mit `translateX(-50%)` mittig).
    // Liefe sie in der Bewegung mit, stuende die Tafel um eine halbe Breite
    // daneben, bis zum letzten Bild.
    transform: "none",
  });
  return kachel.animate(
    zurueck ? [rahmen(nach), rahmen(von)] : [rahmen(von), rahmen(nach)],
    { duration: GROSS_DAUER, easing: GROSS_KURVE, fill: zurueck ? "forwards" : "none" });
}
function kachelGross(kennung) {
  const vorher = z.gross;
  const neu = kennung || null;
  if (vorher === neu) return;
  const grund = $("kachel-grund");
  const fertigSetzen = () => {
    z.gross = neu;
    for (const k of document.querySelectorAll(".bereich.gross")) k.classList.remove("gross");
    if (z.gross && $(z.gross)) $(z.gross).classList.add("gross");
    grund.classList.toggle("an", !!z.gross);
    grossKnoepfeZeichnen();
    fussEinpassenBald();
  };
  // Zuerst eine offene schliessen, mit Bewegung zurueck an ihren Platz.
  if (vorher && $(vorher)) {
    const kachel = $(vorher);
    // `von` ist das Ziel der Bewegung (der Platz im Raster), `nach` die Lage,
    // in der die Kachel gerade steht: die Verschiebung rechnet vom
    // jetzigen Rechteck aus. Vertauscht wuchs die Kachel beim Schliessen
    // noch weiter.
    const a = grossBewegung(kachel, grossVon, kachel.getBoundingClientRect(), true);
    if (typeof grund.animate === "function" && !neu) {
      grund.animate([{ opacity: 1 }, { opacity: 0 }],
                    { duration: GROSS_DAUER, easing: "ease-in", fill: "forwards" });
    }
    let erledigt = false;
    const weiter = () => {
      if (erledigt) return;
      erledigt = true;
      if (a) a.cancel();
      z.gross = null;
      kachel.classList.remove("gross");
      if (grossPlatz) { grossPlatz.remove(); grossPlatz = null; }
      grund.classList.remove("an");
      grund.getAnimations && grund.getAnimations().forEach((x) => x.cancel());
      if (neu) kachelGross(neu); else fertigSetzen();
    };
    if (a) {
      a.onfinish = weiter;
      // Absicherung wie bei `springeZu`: liefert die Ansicht keine Bilder,
      // laeuft keine Animation zu Ende. Dann eben ohne Bewegung zurueck.
      setTimeout(weiter, GROSS_DAUER + 120);
    } else {
      weiter();
    }
    return;
  }
  // Oeffnen: Lage im Raster merken, gross setzen, vom alten Rechteck her.
  const kachel = $(neu);
  if (!kachel) return;
  grossVon = kachel.getBoundingClientRect();
  // Ein Platzhalter haelt ihren Platz im Raster frei:
  // ohne ihn rueckte die Nachbarkachel derselben Spalte nach oben, lag
  // hinter der Tafel, und beim Zurueckgehen fehlte sie.
  const stil = getComputedStyle(kachel);
  grossPlatz = el("div", "kachel-platz");
  grossPlatz.style.height = grossVon.height + "px";
  grossPlatz.style.flex = stil.flex;
  grossPlatz.style.order = stil.order;
  grossPlatz.style.margin = stil.margin;
  kachel.parentNode.insertBefore(grossPlatz, kachel);
  fertigSetzen();
  const auf = grossBewegung(kachel, grossVon, kachel.getBoundingClientRect(), false);
  if (auf) setTimeout(() => auf.cancel(), GROSS_DAUER + 120);
  if (typeof grund.animate === "function") {
    grund.animate([{ opacity: 0 }, { opacity: 1 }], { duration: GROSS_DAUER, easing: "ease-out" });
  }
}
function grossKnoepfeZeichnen() {
  const s = t();
  for (const b of document.querySelectorAll(".gross-knopf")) {
    const an = z.gross === b.dataset.kachel;
    b.setAttribute("aria-pressed", String(an));
    b.title = an ? s.verkleinern : s.vergroessern;
    b.setAttribute("aria-label", b.title);
    const bild = zeichenSinnbild("x", { x: an ? GROSS_ZU : GROSS_AUF });
    bild.setAttribute("width", "15");
    bild.setAttribute("height", "15");
    b.replaceChildren(bild);
  }
}

/* Eine Kachel kurz mit dem Ring zeigen. */
function blitzen(kennung, ms) {
  const k = $(kennung);
  if (!k) return;
  k.classList.add("blitz");
  setTimeout(() => k.classList.remove("blitz"), ms);
}

export { ANLEITUNG_VERZUG, BLITZ_DAUER, blitzen, grossKnoepfeZeichnen, kachelGross,
        UEBERNAHME_DAUER };
