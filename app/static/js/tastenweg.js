/* MASCHERA, Oberflaeche: Der Weg mit der Tastatur.
 *
 * Tab folgt dem Arbeitsweg, im Dialog bleibt er im Dialog; Pfeile in Gruppen.
 */

"use strict";

import { $ } from "./grund.js";

/* Tab folgt dem Arbeitsweg, nicht den Spalten. Im Quelltext steht 05 unter 01 in derselben Spalte, und Tab
 * sprang von 01 nach 05, bevor es 02 erreichte, mit einem Halt an jedem
 * kleinen Knopf dazwischen. Jetzt: nur Felder und Hauptknoepfe, in der
 * Reihenfolge der Schritte. Shift-Tab geht denselben Weg genau zurueck; ein
 * zweiter Weg rueckwaerts haette Stellen, von denen Tab vorwaerts nicht
 * weiss, wohin.
 *
 * Die Nebenknoepfe einer Kachel (Leeren, Kopieren, Herunterladen,
 * Vergroessern, Beispiel, Datei, Dienstmenue, Vokabular) erreicht man mit
 * den Pfeiltasten, sobald ein Knopf der Kachel den Fokus hat. 02 und das
 * Vokabular sind dabei eine Gruppe, das Vokabular hat keinen Hauptknopf.
 * Deaktivierte und unsichtbare Elemente fallen von selbst heraus. */
// Seit 3.0.0 in der Reihenfolge, in der man es
// sieht: oben «Neu» und die zwei Schritte, dann die Karten, und der untere
// «Neu» links vor «Kopieren», wie er dort steht.
const ARBEITSWEG = [
  "knopf-neu-oben", "ansicht-maske", "ansicht-ki",
  "orig", "knopf-maskieren",
  "reiter-text", "reiter-vok",
  "maskiert", "maskiert-feld", "knopf-uebernahme",
  "knopf-vorlagen", "prompt", "knopf-senden",
  "antwort04", "knopf-einpflegen04",
  "final", "knopf-neu-unten", "knopf-final-kopieren",
  "knopf-neu",
];
// Die Stelle einer Kachel auf dem Weg. «Neu» steht vor den Schritten (seit
// 25.11.2026), kommt im Weg aber weiter zuletzt: zuerst wird gearbeitet.
const WEGRANG = { b01: 1, b02: 2, bvok: 2, b03: 3, b04: 4, b05: 5 };
const WEGENDE = new Set(["knopf-neu"]);

function bedienbar(k) {
  return !!k && !k.disabled && !k.hidden && !(k.tabIndex < 0)
    && k.getClientRects().length > 0;
}

// Die Hauptknoepfe stehen seit 3.0.0 UNTER ihrer Karte, in einer
// eigenen Leiste ausserhalb von `.bereich`. Ohne diese Zuordnung hatten sie
// den Rang 0 und Tab sprang von einem Nebenknopf ueber sie hinweg.
const LEISTENRANG = { unter01: 1, weiterleiste: 2, unter03: 3, unter04: 4, unter05: 5 };
function wegRang(k) {
  if (WEGENDE.has(k.id)) return 6;
  const b = k.closest(".bereich");
  if (b) return WEGRANG[b.id] || 0;
  const l = k.closest("#unter01, #weiterleiste, #unter03, #unter04, #unter05");
  return (l && LEISTENRANG[l.id]) || 0;
}

// Liegt `a` auf dem Weg vor `b`? Erst die Kachel, darin der Quelltext.
function wegDavor(a, b) {
  const ra = wegRang(a), rb = wegRang(b);
  if (ra !== rb) return ra < rb;
  return !!(a.compareDocumentPosition(b) & 4);   // DOCUMENT_POSITION_FOLLOWING
}

// Das naechste (vor) bzw. vorherige Element auf dem Weg, oder null am Ende.
// Von einem Nebenknopf aus geht es dort weiter, wo er in seiner Kachel steht.
function wegSchritt(von, vor) {
  const weg = ARBEITSWEG.map($).filter(bedienbar);
  const i = weg.indexOf(von);
  if (i >= 0) return weg[i + (vor ? 1 : -1)] || null;
  if (vor) return weg.find((w) => wegDavor(von, w)) || null;
  return weg.filter((w) => wegDavor(w, von)).pop() || null;
}

// Was vor und nach dem Raster den Fokus nimmt: Kopfzeile und Fusszeile.
function randElemente(wo) {
  const wahl = wo === "kopf" ? "#kopfzeile button, #kopfzeile select"
                             : "footer a[href], footer button";
  return [...document.querySelectorAll(wahl)].filter(bedienbar);
}

// Ein offener Dialog haelt den Fokus: Tab laeuft darin im Kreis und nicht
// in die Seite dahinter (Gesamtanalyse 1.12.2026, G9; WCAG 2.1.2). Die
// Rueckfrage liegt ueber den Einstellungen, deshalb zuerst.
const DIALOGE = ["frage", "einst", "willkommen", "anleitung", "seite"];
function offenerDialog() {
  for (const id of DIALOGE) {
    const d = $(id);
    if (d && !d.hidden) return d;
  }
  return null;
}

function tabImDialog(e, dialog, ziel, vor) {
  const teile = Array.from(dialog.querySelectorAll(
    "button, a[href], input, select, textarea, [tabindex]")).filter(bedienbar);
  if (!teile.length) return;
  const i = teile.indexOf(ziel);
  let nach = null;
  if (i === -1) nach = vor ? teile[0] : teile[teile.length - 1];
  else if (vor && i === teile.length - 1) nach = teile[0];
  else if (!vor && i === 0) nach = teile[teile.length - 1];
  if (nach) { e.preventDefault(); nach.focus(); }
}

function tabWeg(e) {
  if (e.key !== "Tab" || e.ctrlKey || e.altKey || e.metaKey) return;
  // Wer mit der Tastatur geht, sieht den Fokus auch in den randlosen
  // Textfeldern (G9). Mit der Maus bleibt es beim Schreibstrich.
  document.documentElement.setAttribute("data-tastatur", "1");
  const ziel = e.target, vor = !e.shiftKey;
  if (!ziel || !ziel.closest) return;
  const dialog = offenerDialog();
  if (dialog) { tabImDialog(e, dialog, ziel, vor); return; }
  let nach = null;
  if ($("raster").contains(ziel) || ARBEITSWEG.includes(ziel.id)) {
    // In einem offenen Menue (Vorlagen, Dienste) gilt der Weg des Menues.
    if (ziel.closest(".vorlagen-menu, .dienstmenu")) return;
    nach = wegSchritt(ziel, vor);
    // Am Ende des Wegs hinaus, nicht zurueck in den Quelltext: sonst fiele
    // Tab nach «Neu» in Spalte 2. Die Fusszeile hat heute nichts
    // Bedienbares, dann geht es oben in der Kopfzeile weiter.
    if (!nach) {
      const kopf = randElemente("kopf"), fuss = randElemente("fuss");
      nach = vor ? (fuss[0] || kopf[0])
                 : (kopf[kopf.length - 1] || fuss[fuss.length - 1]);
    }
  } else {
    // Aus der Kopfzeile hinein und aus der Fusszeile zurueck: auf den Weg,
    // nicht auf den ersten Knopf im Quelltext.
    const kopf = randElemente("kopf"), fuss = randElemente("fuss");
    const weg = ARBEITSWEG.map($).filter(bedienbar);
    if (vor && ziel === kopf[kopf.length - 1]) nach = weg[0];
    else if (!vor && ziel === fuss[0]) nach = weg[weg.length - 1];
  }
  if (nach) { e.preventDefault(); nach.focus(); }
}

// Die Pfeilgruppe einer Kachel: alles Bedienbare ausser den Textfeldern.
function pfeilGruppe(k) {
  const b = k.closest(".bereich");
  if (!b) return [];
  const kacheln = b.id === "b02" || b.id === "bvok"
    ? [$("b02"), $("bvok")] : [b];
  return kacheln.flatMap((x) => [...x.querySelectorAll(
    "button, input[type=search], #ablage")]).filter(bedienbar);
}

function pfeilWeg(e) {
  if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
  if (e.ctrlKey || e.altKey || e.metaKey || e.shiftKey) return;
  const ziel = e.target;
  // Von Knoepfen aus. Im Suchfeld bewegen die Pfeile die Einfuegemarke und
  // springen erst am Rand des Textes weiter, in Textfeldern gar nicht.
  if (!ziel || !ziel.closest) return;
  if (ziel.tagName === "INPUT") {
    const rechts = e.key === "ArrowRight", l = ziel.value.length;
    if (ziel.selectionStart !== ziel.selectionEnd) return;
    if (rechts ? ziel.selectionEnd !== l : ziel.selectionStart !== 0) return;
  } else if (!(ziel.tagName === "BUTTON" || ziel.id === "ablage")) return;
  if (!$("raster").contains(ziel) || ziel.closest(".vorlagen-menu, .dienstmenu")) return;
  const gruppe = pfeilGruppe(ziel);
  const i = gruppe.indexOf(ziel);
  if (i < 0 || gruppe.length < 2) return;
  const n = gruppe.length;
  e.preventDefault();
  gruppe[(i + (e.key === "ArrowRight" ? 1 : -1) + n) % n].focus();
}

export { pfeilWeg, tabWeg };
