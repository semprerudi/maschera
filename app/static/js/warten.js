/* MASCHERA, Oberflaeche: Warten auf den Dienst.
 *
 * Balken und Restzeit, die gesperrte Seite, Abbrechen.
 */

"use strict";

import { $, laufBeenden, neueKennung, restWort, t, z } from "./grund.js";
import { gestapelt } from "./ansicht.js";

/* --- Warten -----------------------------------------
 *
 * EIN kleiner Dialog fuer jede Wartezeit: Datei lesen (01), Maskieren (02),
 * maskierte Datei bauen (02). Vorher waren es drei Balken an drei Stellen. Gestapelt steht er mittig im Fenster; in drei
 * Spalten mittig in der Kachel, die arbeitet. Ein- und ausgeblendet wird im
 * CSS (`@starting-style`), damit `hidden` sofort stimmt.
 *
 * Er wartet nie endlos: «Abbrechen» und nach 15 Minuten die Zeitgrenze
 * brechen die Anfrage ab. Eine kaputte Datei liess ihn vorher stehen.
 */
const WARTEN_HOECHSTENS = 15 * 60 * 1000;
function warteAuf(kachel, text, art) {
  const w = $("warten");
  const ziel = gestapelt() ? document.body : ($(kachel) || document.body);
  if (w.parentNode !== ziel) {
    if (w.parentNode && w.parentNode.classList) w.parentNode.classList.remove("wartet");
    ziel.append(w);
  }
  w.classList.toggle("im-feld", ziel !== document.body);
  if (ziel !== document.body) ziel.classList.add("wartet");
  $("warten-text").textContent = text;
  $("warten-ab-text").textContent = t().wartenAb;
  w.classList.remove("meldet", "nachweis");
  $("warten-details").hidden = true;
  z.warteMeldung = null;
  z.warteStellen = null;
  z.warteArt = art || "";
  const lauf = $("lauf");
  lauf.hidden = false;
  lauf.classList.add("unbestimmt");
  lauf.title = "";
  $("lauf-fuellung").style.width = "";
  $("lauf-wort").textContent = "";
  $("lauf-schritt").textContent = "";
  z.warteSeit = (window.performance || Date).now();
  clearTimeout(z.warteUhr);
  const abbruch = new AbortController();
  z.warteAbbruch = abbruch;
  const kennung = neueKennung();
  z.laufKennung = kennung;
  abbruch.signal.addEventListener("abort", () => laufBeenden(kennung));
  z.warteGrund = null;
  z.warteUhr = setTimeout(() => {
    z.warteGrund = "zeit";
    abbruch.abort();
  }, WARTEN_HOECHSTENS);
  w.hidden = false;
  seiteSperren(w);
  return abbruch.signal;
}

/* Solange der Dialog steht, ist der Rest der Seite gesperrt.
 * `inert` auf allem neben dem Weg vom Dialog zur Seite: der Dialog selbst
 * bleibt bedienbar, auch wenn er in einer Karte sitzt. */
function seiteSperren(w) {
  seiteFrei();
  for (let k = w; k && k !== document.body && k.parentElement; k = k.parentElement) {
    for (const g of k.parentElement.children) {
      if (g === k || g.inert || g.tagName === "SCRIPT") continue;
      g.inert = true;
      g.classList.add("gesperrt");
      z.gesperrt.push(g);
    }
  }
}

function seiteFrei() {
  for (const g of z.gesperrt) { g.inert = false; g.classList.remove("gesperrt"); }
  z.gesperrt = [];
}

function warteZu() {
  clearTimeout(z.warteUhr);
  z.warteUhr = null;
  z.warteAbbruch = null;
  $("warten").hidden = true;
  seiteFrei();
}

/* Der Dialog bleibt stehen und meldet, was schiefging: eine Word-Datei, die die Nachlese zurueckhielt,
 * meldete sich in 01 unter der Ablage, und wer in 02 geklickt hatte, sah
 * «gar nichts». `satz` ist eine Funktion, wie bei `meldungsZeile`. */
function warteMeldet(satz, stellen) {
  const w = $("warten");
  z.warteMeldung = satz;
  z.warteStellen = stellen || null;
  w.classList.add("meldet");
  // Eine Warnung nach dem Herunterladen (die Datei ist da) liest sich als
  // Text, nicht als Fehler in Orange.
  w.classList.toggle("nachweis", !!stellen);
  $("lauf").hidden = true;
  $("warten-text").textContent = satz();
  $("warten-details").hidden = !stellen;
  $("warten-details").open = false;
  $("warten-details-titel").textContent = t().dokumentRestWo;
  $("warten-details-text").textContent = stellen ? stellen() : "";
  $("warten-ab-text").textContent = t().schliessen;
  w.hidden = false;
}

function warteAbbrechen() {
  if (z.warteMeldung) {
    z.warteMeldung = null;
    $("warten").classList.remove("meldet");
    warteZu();
    return;
  }
  if (!z.warteAbbruch) return;
  z.warteGrund = "hand";
  z.warteAbbruch.abort();
}

/* Ein Abbruch ist kein Serverfehler: er sagt, wer abgebrochen hat. */
function istAbbruch(e) {
  return !!e && e.name === "AbortError";
}
// Eine Funktion, kein Satz: die Zeile wechselt mit der Sprache.
function abbruchSatz() {
  const grund = z.warteGrund;
  return () => grund === "zeit" ? t().wartenZeit : t().wartenAbgebrochen;
}

function laufAnzeigen(stand) {
  // Ein Rennen: ist der Lauf in wenigen Millisekunden vorbei, kommt die
  // Antwort von `fortschrittHolen` NACH `laufAus` an und machte den Balken
  // wieder sichtbar — wandernd und ohne Ende. Die Wache steht HIER und nicht
  // nur an der Abfrage: so ist jede spaete Meldung wirkungslos, gleich woher
  // sie kommt.
  if (!z.laeuft) return;
  const kasten = $("lauf");
  const fuellung = $("lauf-fuellung");
  const wort = $("lauf-wort");
  const st = t();
  kasten.hidden = false;
  // Erst nach einem Augenblick: auf dem eigenen Geraet ist sie sofort drueben.
  const u = z.uebertragung;
  if (u && (window.performance || Date).now() - u.seit > 700) {
    kasten.classList.toggle("unbestimmt", u.anteil === null);
    fuellung.style.width = u.anteil === null ? "" : Math.round(u.anteil * 100) + "%";
    kasten.title = "";
    $("lauf-schritt").textContent = st.lSchritt[u.art];
    wort.textContent = u.anteil === null ? seitWort(st).replace(/^ · /, "")
      : Math.round(u.anteil * 100) + " %" + seitWort(st);
    return;
  }
  if (!stand || !stand.von) {
    kasten.classList.add("unbestimmt");
    fuellung.style.width = "";
    // Noch keine Zahl: die laufende Zeit zeigt, dass gearbeitet wird.
    wort.textContent = seitWort(st).replace(/^ · /, "");
    $("lauf-schritt").textContent = z.warteArt === "maskieren" ? st.lWartet : "";
    return;
  }
  kasten.classList.remove("unbestimmt");

  // Die letzten 8 % gehoeren dem Rest der Kette. Die Fenster decken NUR die
  // Modellerkennung ab — davor liegt das Zerlegen, danach Regeln,
  // Zusammenfuehren und Ersetzen. Ein Balken, der beim letzten Fenster voll
  // dasteht und dann noch eine Sekunde rechnet, haelt seine Zusage nicht.
  // Lieber 92 % und ehrlich.
  const MODELLTEIL = 0.92;
  const roh = Math.max(0, Math.min(1, stand.schritt / stand.von));
  // Seiten lesen und schwaerzen zaehlen ganz: dort
  // folgt nach der letzten Seite nichts Nennenswertes mehr.
  const anteil = stand.phase === "maskieren" ? 0.96
    : stand.phase === "modell" ? roh * MODELLTEIL : roh;
  fuellung.style.width = Math.round(anteil * 100) + "%";

  // «Fenster 9 von 12» ist ehrlich (der einzige Wert, den der Server vorher
  // exakt kennt), sagt dem Anwender aber nichts. Die Zahl bleibt als Tooltip;
  // sichtbar steht der Prozentsatz und, sobald er sich schaetzen laesst, die
  // Restzeit.
  kasten.title = stand.phase === "modell" ? st.lModell
    .replace("{}", stand.schritt).replace("{}", stand.von) : "";

  if (stand.phase === "maskieren") {
    wort.textContent = seitWort(st).replace(/^ · /, "");
    $("lauf-schritt").textContent = st.lMaskieren;
    return;
  }

  // Was gerade geschieht, bei einem PDF mit der Seite (seit 3.1.0).
  const schritt = st.lSchritt[stand.was] || "";
  $("lauf-schritt").textContent = schritt && stand.seiten > 1
    ? schritt + " · " + st.lSeite.replace("{}", stand.seite).replace("{}", stand.seiten)
    : schritt;
  wort.textContent = Math.round(anteil * 100) + " %"
    + (z.warteArt !== "dokument" && restTeil(stand, st) || seitWort(st));
}

/* Solange keine Restzeit feststeht: wie lange es schon dauert. Beim Erstellen
 * einer Datei immer: lesen, ersetzen und kontrollieren sind verschieden
 * schnell, und die Hochrechnung lag daneben (Meldung 22.12.2026). Die Zahl
 * zaehlt mit jeder Abfrage weiter, auch wenn der Balken an einer grossen
 * Stelle steht; so sieht man, dass nichts haengt. */
function seitWort(st) {
  const ms = (window.performance || Date).now() - (z.warteSeit || 0);
  return z.warteSeit && ms >= 3000 ? " · " + st.lSeit.replace("{}", restWort(ms)) : "";
}

/* Die Restzeit. Drei Regeln:
 *
 * 1. Hochgerechnet aus dem Durchschnitt seit Beginn der Messung, nicht aus
 *    dem letzten Schritt: ein langsames Fenster wirft sie nicht um.
 * 2. Erst nach 2 Sekunden und zwei Schritten; vorher steht nur der Prozentsatz.
 * 3. Sie waechst nie. Angezeigt wird das Kleinere aus der neuen Schaetzung
 *    und der alten, um die verstrichene Zeit heruntergezaehlt. Laeuft sie so
 *    unter eine Sekunde, waehrend noch gerechnet wird, faellt sie weg, statt
 *    stehen zu bleiben oder wieder zu steigen. */
const REST_AB_MS = 2000;

function restTeil(stand, st) {
  const jetzt = (window.performance || Date).now();
  if (!z.laufMessung || z.laufMessung.schritt > stand.schritt
      || z.laufMessung.von !== stand.von) {
    z.laufMessung = { zeit: jetzt, schritt: stand.schritt, von: stand.von,
                      gezeigt: null, gezeigtAm: 0, aus: false };
  }
  const m = z.laufMessung;
  const fenster = stand.schritt - m.schritt;
  const verstrichen = jetzt - m.zeit;
  if (m.aus || fenster < 2 || verstrichen < REST_AB_MS) return "";
  const schaetzung = verstrichen / fenster * Math.max(0, stand.von - stand.schritt);
  const rest = m.gezeigt === null ? schaetzung
    : Math.min(schaetzung, m.gezeigt - (jetzt - m.gezeigtAm));
  m.gezeigt = rest;
  m.gezeigtAm = jetzt;
  if (rest < 1000) {
    // Unter einer Sekunde bei laufender Arbeit: weg damit, fuer den Rest
    // dieses Laufs. Eine Zahl, die bei «1 s» stehen bleibt, ist falsch.
    m.aus = stand.schritt < stand.von;
    return "";
  }
  return " · " + st.lRest.replace("{}", restWort(rest));
}

function laufAus() {
  clearTimeout(z.fortschrittUhr);
  z.fortschrittUhr = null;
  z.laufMessung = null;
  z.laufKennung = "";
  $("lauf").hidden = true;
  $("lauf").classList.remove("unbestimmt");
  $("lauf-fuellung").style.width = "";
  warteZu();
}

/* Ein Zeitgeber, der sich SELBST neu stellt — kein `setInterval`. Ist der
 * Server beschaeftigt, staut ein Intervall die Anfragen auf, und die
 * Anzeige haengt der Rechnung hinterher, die sie beschreibt.
 */
async function fortschrittHolen() {
  if (!z.laeuft) return;
  // Unterwegs weiss der Server noch nichts, und die Frage bliebe im selben Netz haengen.
  if (z.uebertragung) {
    laufAnzeigen(null);
    z.fortschrittUhr = setTimeout(fortschrittHolen, 250);
    return;
  }
  try {
    const a = await fetch("/api/fortschritt?lauf=" + z.laufKennung);
    // Nach JEDEM `await` neu fragen, ob noch gelaufen wird. Zwischen dem
    // Absenden und der Antwort kann der Lauf zu Ende sein.
    if (a.ok && z.laeuft) laufAnzeigen(await a.json());
  } catch (e) { /* das Maskieren laeuft weiter; nur die Anzeige nicht */ }
  if (z.laeuft) z.fortschrittUhr = setTimeout(fortschrittHolen, 250);
}

/* `warteZu` braucht im Betrieb nur dieser Teil; `test_groessen.py` ruft sie im Browser. */
export { abbruchSatz, fortschrittHolen, istAbbruch, laufAnzeigen, laufAus, warteAbbrechen, warteAuf,
        warteMeldet, warteZu };
