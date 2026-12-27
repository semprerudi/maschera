/* MASCHERA, Oberflaeche: Vokabular einpflegen, verwerfen, neu beginnen.
 */

"use strict";

import { $, fehlerText, frage, meldungsZeile, t, z, zurueckwandeln } from "./grund.js";
import { ZULETZT_SPEICHER } from "./kontext.js";
import { tippWeg } from "./maskentext.js";
import { schrittMitteMarkieren, springeZu, vorschauVorgabe, zeichne } from "./ansicht.js";
import { zeichneEinpflegenZeile } from "./verbinde.js";
import { blitzen, kachelGross } from "./grosskachel.js";
import { suchStand } from "./start.js";

/* Die Aufloesung der Antwort aus Bereich 04.
 *
 * Seit 2.1 sieht man, was geschieht: eine Sekunde
 * lang leuchtet zuerst das Vokabular, das angewendet wird, daneben «wird
 * angewendet» mit Ladezeichen; danach leuchtet 05, wo das Ergebnis steht.
 * Das Ergebnis selbst wartet nicht auf die Bewegung — nur Ring, Wort und
 * Sprung folgen dem Takt.
 */
/* Takt:
 * Ring am Vokabular bis 450 ms, dann 0.2 s Ausblenden (`transition` an
 * `.bereich::after`), erst danach der Ring an 05. Waehrenddessen haelt
 * `z.einpflegenLaeuft` den Dauerring `.amzug` von 05 zurueck — er kaeme
 * sonst mit dem Ergebnis sofort, gleichzeitig mit dem Vokabular.
 */
const EINPFLEGEN_VOK = 450;
const EINPFLEGEN_05 = 650;
async function einpflegen(text) {
  if (!text || !text.trim()) return;
  const w = (z.antwort && z.antwort.woerterbuch) || {};
  const beginn = Date.now();
  const wort = $("vok-anwenden");
  $("vok-anwenden-text").textContent = t().anwenden;
  wort.classList.add("an");
  // Untereinander steht das Vokabular weit oben. Damit man den Schritt
  // trotzdem sieht, leuchtet zwischen 04 und 05 eine eigene Zeile auf. Nebeneinander blendet das CSS sie aus.
  z.einpflegenLaeuft = true;
  z.schrittMitte = null;
  zeichneEinpflegenZeile();
  schrittMitteMarkieren();
  // Gleich ans Ende: dort sieht man
  // die Zeile mit dem Ladezeichen, 05 sich fuellen und danach «eingepflegt».
  springeZu("version");
  blitzen("bvok", EINPFLEGEN_VOK);
  try {
    z.final = await zurueckwandeln(text, w);
    zeichne();
    setTimeout(() => {
      wort.classList.remove("an");
      z.einpflegenLaeuft = false;
      zeichneEinpflegenZeile();
      // Das Ende des Weges. Untereinander GANZ nach unten, nicht nur an den
      // Anfang von 05: sonst blieben Knoepfe, «+ Neu» und Fusszeile unter
      // dem Rand.
      // Ziel ist die Fassungsnummer in der Fusszeile; der Rollstand wird am
      // Seitenende von selbst begrenzt. Nebeneinander tut `springeZu` nichts.
      springeZu("version");
      schrittMitteMarkieren();
    }, Math.max(0, EINPFLEGEN_05 - (Date.now() - beginn)));
  } catch (e) {
    wort.classList.remove("an");
    z.einpflegenLaeuft = false;
    zeichneEinpflegenZeile();
    schrittMitteMarkieren();
    $("fehler").replaceChildren(
      meldungsZeile("fehler-text", () => fehlerText(e)));
  }
}

function hatWoerterbuch() {
  return !!(z.antwort && z.antwort.woerterbuch &&
            Object.keys(z.antwort.woerterbuch).length);
}

/* Dasselbe vor «Neu», «Beispiel» und einer neuen Datei: das Woerterbuch per
 * Knopf wegzuwerfen ist genauso endgueltig wie per Schliessen. */
/* «Neu» leert das GANZE Formular, nicht nur Spalte 1. Wer ein zweites
 * Dokument beginnt, arbeitete sonst mit dem Prompt und der Antwort des
 * vorigen weiter — bei einem Werkzeug, dessen Zweck das Trennen von
 * Dokumenten ist, die falsche Vorgabe.
 *
 * Gespeicherte Vorlagen bleiben. Geleert wird das FELD, nicht der Vorrat.
 */
function allesLeeren() {
  z.orig = "";
  z.datei = null;
  z.dateien = [];
  z.dateiText = "";
  z.antwort = null;
  z.bearbeiten = false;
  z.uebernommen = false;
  z.vokMeldung = null;
  z.prompt = "";
  z.vorlage = null;
  z.antwort04 = "";
  z.final = null;
  // Auch die Anzeige zurueck: aufgeklappte Tafeln zeigten sonst nur noch
  // den Platzhaltersatz.
  z.hinausAuf = vorschauVorgabe();
  z.hinweiseAuf = false;
  z.uebernahmeLaeuft = false;
  // Seit 2.2 auch das Uebrige, was eine Sitzung hinterlaesst (Musterfrage
  // zu 12.49): offene Rubriken im Rechtsklickmenue, Suchwoerter und Filter,
  // die vergroesserte Kachel. Nach «Neu» sieht MASCHERA aus wie beim Start.
  z.kontextOffen = new Set(["zuletzt", "haeufig"]);
  z.kontextSuche = "";
  z.vokSuche = "";
  z.vokFilter = "alle";
  z.vorlagenFilter = "";
  for (const id of ["vok-suche", "vorlagen-filter"]) {
    const e = $(id);
    if (e) { e.value = ""; suchStand(e); }
  }
  if (z.gross) kachelGross(null);
  // Auch das Bearbeitungsfeld von 02: dort blieb von Hand geaenderter Text
  // der vorigen Sitzung stehen (Gegenpruefung 28.11.2026).
  for (const feld of ["orig", "prompt", "antwort04", "maskiert-feld", "final"]) {
    const e = $(feld);
    if (e) e.value = "";
  }
  // Auch, was ausserhalb der Felder liegt: der letzte Tipp mit Klartext, der
  // von Hand bearbeitete Endtext und die zuletzt gesetzten Tags, unter denen
  // besonders schuetzenswerte sein koennen (Gegenpruefung 28.11.2026).
  z.finalBearbeitet = null;
  tippWeg();
  try { window.sessionStorage.removeItem(ZULETZT_SPEICHER); }
  catch (e) { /* kein Speicher, nichts zu leeren */ }
  $("fehler").replaceChildren();
}

async function verwerfenOk() {
  // Zwei Verluste, nicht einer: das Woerterbuch UND getippter Text, der noch
  // nie maskiert wurde. Wer eine Seite Text tippt und dann eine Datei ablegt,
  // verloere sonst den Text wortlos — `laufen` ueberschreibt `z.orig` mit dem
  // Inhalt der Datei.
  if (hatWoerterbuch()) {
    return frage(t().verwerfenVok.replace(
      "{}", String(Object.keys(z.antwort.woerterbuch).length)));
  }
  // Getippter Text ohne Lauf. Der Vergleich geht gegen das Feld und nicht
  // gegen `z.orig`, weil das Feld den letzten Tastendruck sicher hat.
  if (($("orig").value || "").trim()) {
    return frage(t().verwerfenText);
  }
  return true;
}

/* Eigene Wache fuer «Neu», weil es das ganze Formular leert.
 *
 * `verwerfenOk` fragt nach dem Woerterbuch und nach Spalte 1 — zu wenig,
 * sobald auch Prompt, Antwort und finaler Text weggeraeumt werden. Wer eine
 * leere Spalte 1 hat, aber eine eingefuegte Antwort, kaeme sonst wortlos
 * um sie.
 */
async function neuOk() {
  // EINE Frage, nicht zwei hintereinander: «Neu» wirft alles weg, und genau
  // das sagt der Satz.
  const weiteres = hatWoerterbuch()
    || ($("orig").value || "").trim()
    || (z.prompt || "").trim()
    || (z.antwort04 || "").trim()
    || (z.final && z.final.text);
  if (weiteres) return frage(t().neuAlles);
  return true;
}

export { allesLeeren, einpflegen, hatWoerterbuch, neuOk, verwerfenOk };
