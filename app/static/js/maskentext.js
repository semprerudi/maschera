/* MASCHERA, Oberflaeche: Der maskierte Text in Spalte 2.
 *
 * Platzhalter als Marken, ihre Tipps und die Tipps der Knoepfe.
 */

"use strict";

import { $, el, farbe, PH_RE, SRC_STYLE, t, typOf, z } from "./grund.js";

/* --- Spalte 2: der maskierte Text --------------------------------------- */

/* Die Einfaerbung ist das eigentliche Gestaltungsproblem: bei vielen
 * Fundstellen steht etwa alle 80 Zeichen ein Platzhalter, und zu grell
 * eingefaerbt wird der Text unlesbar. Deshalb helle Flaeche, Farbe nur in
 * Rand und Schrift — und die Quelle im Randstil statt in einer weiteren
 * Farbe.
 */
function platzhalter(text, span) {
  const typ = typOf(text);
  const c = farbe(typ);
  const s = el("span", "ph");
  s.textContent = text;
  s.dataset.ph = text;
  s.style.background = c[0];
  s.style.color = c[2];
  s.style.border = (span && SRC_STYLE[span.quelle]) || ("1px solid " + c[1]);
  // Kein `title` mehr (seit 2.1): der Browser-Tooltip blieb ueber dem
  // Klappmenue haengen und zeigte eine Konfidenz, die niemand lesen konnte.
  // Den eigenen zeigt `tippZeigen()`: Originalwert und Herkunft.
  s.addEventListener("mouseenter", () => tippZeigen(s));
  s.addEventListener("mouseleave", tippWeg);
  if (span) {
    if (span.vertrauen != null) s.dataset.vertrauen = String(span.vertrauen);
    s.dataset.tag = span.tag;
    s.dataset.quelle = span.quelle;
    s.dataset.ph = span.platzhalter || text;
  }
  return s;
}

/* Der Tooltip am Platzhalter (seit 2.1, Feedback 20.10.2026).
 *
 * Erste Zeile der Originalwert, denn danach sucht, wer ueber eine Maske
 * faehrt. Zweite Zeile, WODURCH maskiert wurde, als Satz statt als
 * Kennwort. Die Konfidenz des Modells steht nicht mehr da: sie half bei
 * keiner Entscheidung.
 *
 * Ein eigenes Element statt `title`, damit es zum Design passt und beim
 * Oeffnen des Klappmenues verschwindet. Gesetzt wird nur `textContent`.
 */
function tippZeigen(ph) {
  const tipp = $("tipp");
  if (!tipp || !$("kontext").hidden) return;
  const schluessel = ph.dataset.ph;
  const wert = ((z.antwort && z.antwort.woerterbuch) || {})[schluessel];
  if (wert === undefined) return;
  const st = t();
  const herkunft = (st.maskiertDurch || {})[ph.dataset.quelle] || st.maskiertSonst;
  // Im Vokabular steht der Originalwert in der Spalte daneben; dort zeigt
  // der Tooltip nur, wodurch und wie sicher.
  const zeilen = ph.dataset.ohneWert ? [] : [el("div", "tipp-wert", wert)];
  zeilen.push(el("div", "tipp-herkunft", herkunft));
  // Die Sicherheit in Prozent, wie Menschen sie lesen. Nur wo das Modell
  // eine liefert; Muster und Regeln kennen keine.
  const v = parseFloat(ph.dataset.vertrauen);
  if (Number.isFinite(v)) {
    zeilen.push(el("div", "tipp-herkunft",
      st.sicherheit.replace("{}", String(Math.round(v * 100)))));
  }
  tipp.replaceChildren(...zeilen);
  tipp.hidden = false;
  const r = ph.getBoundingClientRect();
  const k = tipp.getBoundingClientRect();
  const links = Math.max(8, Math.min(r.left, window.innerWidth - k.width - 8));
  const unten = r.bottom + 6 + k.height > window.innerHeight - 8;
  tipp.style.left = links + "px";
  tipp.style.top = (unten ? r.top - 6 - k.height : r.bottom + 6) + "px";
}

/* Bewegt das Rollen von `ziel` den Anker? Ja, wenn die Seite rollt oder
 * ein Kasten, in dem der Anker liegt. Eine Leiste daneben bewegt ihn nicht. */
function rolltUm(ziel, anker) {
  if (!anker) return false;
  return ziel === document || ziel === document.documentElement
    || ziel === document.body || !!(ziel && ziel.contains && ziel.contains(anker));
}

/* Der Tooltip an Knoepfen und Verweisen (seit 2.5, Feedback 27.11.2026).
 *
 * Der Browser setzt den Tooltip eines `title` unter den Mauszeiger, und
 * der Zeiger deckt ihn zu: «Dienst wählen» am Pfeil in 03 war nicht zu
 * lesen. Die Lage des Browser-Tooltips laesst sich nicht steuern. Deshalb
 * zieht dieser Tooltip den `title` beim Hineinfahren ab, merkt ihn sich in
 * `data-titel` und zeigt ihn selbst UEBER dem Element; fehlt dort der
 * Platz, darunter. Beim Hinausfahren kommt der `title` zurueck, ausser das
 * Skript hat inzwischen einen neuen gesetzt.
 *
 * Fuer ALLE `title` der Seite und nicht fuer eine Liste: dieselbe Lage am
 * Rand hatten die Symbolknoepfe in den Fuessen und im Vokabular. Nur bei
 * einer Maus: auf dem Finger gibt es kein Darueberfahren.
 */
const KNOPFTIPP_VERZUG = 450;

function knopftippEinrichten() {
  const tipp = $("knopftipp");
  if (!tipp || !window.matchMedia
      || !window.matchMedia("(hover: hover)").matches) return;
  let ziel = null;
  let uhr = 0;
  let geliehen = false;
  const weg = () => {
    clearTimeout(uhr);
    tipp.hidden = true;
    if (!ziel) return;
    const alt = ziel.getAttribute("data-titel");
    ziel.removeAttribute("data-titel");
    if (geliehen) ziel.removeAttribute("aria-label");
    geliehen = false;
    if (alt && !ziel.hasAttribute("title")) ziel.setAttribute("title", alt);
    ziel = null;
  };
  const zeigen = (k, text) => {
    if (ziel !== k || !k.isConnected) return;
    tipp.textContent = text;
    // Erst links oben messen: am rechten Rand schrumpfte er sonst auf den
    // Rest der Zeile und brach um.
    tipp.style.left = "0px";
    tipp.style.top = "0px";
    tipp.hidden = false;
    const r = k.getBoundingClientRect();
    const b = tipp.getBoundingClientRect();
    const mitte = r.left + r.width / 2 - b.width / 2;
    const links = Math.max(8, Math.min(mitte, window.innerWidth - b.width - 8));
    const oben = r.top - 8 - b.height;
    tipp.style.left = links + "px";
    tipp.style.top = (oben >= 8 ? oben : r.bottom + 8) + "px";
  };
  document.addEventListener("mouseover", (e) => {
    if (ziel && ziel.contains(e.target)) return;
    const k = e.target && e.target.closest ? e.target.closest("[title]") : null;
    weg();
    const text = k && k.getAttribute("title");
    if (!text) return;
    ziel = k;
    k.setAttribute("data-titel", text);
    k.removeAttribute("title");
    // Ein Symbolknopf hat oft nur den `title` als Namen. Ohne ihn las ein
    // Vorleseprogramm unter dem Zeiger bloss «Knopf» (25.12.2026).
    geliehen = !k.hasAttribute("aria-label") && !k.textContent.trim();
    if (geliehen) k.setAttribute("aria-label", text);
    uhr = setTimeout(() => zeigen(k, text), KNOPFTIPP_VERZUG);
  });
  document.addEventListener("mouseout", (e) => {
    if (ziel && !ziel.contains(e.relatedTarget)) weg();
  });
  for (const art of ["mousedown", "keydown", "scroll"]) {
    document.addEventListener(art, weg, true);
  }
}

function tippWeg() {
  // Leeren, nicht nur ausblenden: der Tipp traegt den Klartext eines
  // Platzhalters und blieb sonst im DOM (Gegenpruefung 28.11.2026).
  const tipp = $("tipp");
  if (tipp) { tipp.hidden = true; tipp.replaceChildren(); }
}

/* Was erkannt, aber bewusst nicht ersetzt wurde, rahmt 02 hellgrau. Gibt
 * eine Funktion zurueck, die ein Textstueck zwischen zwei Platzhaltern an
 * `ziel` haengt und die Klartext-Werte darin rahmt. */
function klartextStuecke(ziel, spans) {
  // Was erkannt, aber bewusst nicht ersetzt wurde, bekommt einen hellgrauen
  // Rahmen: sonst sieht «erkannt und stehen gelassen»
  // aus wie «uebersehen». Gesucht wird ueber den WERT in den Textstuecken
  // zwischen den Platzhaltern, nicht ueber die Position: die Positionen
  // gelten im Original, und jede Korrektur von Hand verschiebt den Text.
  const original = z.antwort.original || "";
  const klar = new Map();
  for (const sp of spans) {
    if (!sp.klartext) continue;
    const wert = original.slice(sp.start, sp.end);
    if (wert.trim() && !klar.has(wert)) klar.set(wert, sp.tag);
  }
  const werte = [...klar.keys()].sort((a, b) => b.length - a.length);
  return (seg) => {
    if (!werte.length) { ziel.append(document.createTextNode(seg)); return; }
    let i = 0, von = 0;
    while (i < seg.length) {
      const w = werte.find((x) => seg.startsWith(x, i)
        && !/[\p{L}\p{N}]/u.test(seg[i - 1] || "")
        && !/[\p{L}\p{N}]/u.test(seg[i + x.length] || ""));
      if (!w) { i++; continue; }
      if (i > von) ziel.append(document.createTextNode(seg.slice(von, i)));
      const k = el("span", "klartext-stelle", w);
      k.title = klar.get(w) + " · " + t().klartextStelle;
      ziel.append(k);
      i += w.length; von = i;
    }
    if (von < seg.length) ziel.append(document.createTextNode(seg.slice(von)));
  };
}

function zeichneMaskiert() {
  const ziel = $("maskiert");
  ziel.replaceChildren();
  if (!z.antwort) {
    ziel.append(el("p", "leer", t().leer02));
    return;
  }
  maskiertSetzen(ziel, z.antwort.maskiert || "", z.antwort.spans || []);
}

/* Maskierten Text mit farbigen Platzhaltern in `ziel` setzen. Dieselbe
 * Darstellung in 02 und, seit 2.1, in der Vorschau von 03. Nur `textContent` und Elemente.
 */
function maskiertSetzen(ziel, text, alleSpannen) {
  const spans = alleSpannen.slice();

  // Platzhalter -> Spanne. Die Nummer ist ueber das Dokument stabil, also
  // genuegt normalerweise eine Zuordnung nach Platzhaltertext.
  const nach = {};
  for (const sp of spans) {
    if (sp.platzhalter) nach[sp.platzhalter] = sp;
  }

  // Bei ausgeschaltetem Vokabular ist `platzhalter` null — der maskierte
  // Text traegt die Nummer trotzdem. Ohne Rueckfall verloeren dann alle
  // Fundstellen Quelle und Vertrauen, und eine Modellvermutung bei 0.31
  // saehe aus wie eine Pruefsumme. Deshalb der Reihe nach zuordnen: die
  // Spannen kommen in Dokumentreihenfolge, die Platzhalter auch.
  // Klartext-Stellen sind keine Kandidaten dafuer: sie tragen keine Nummer.
  const reihe = spans.filter((sp) => !sp.platzhalter && !sp.klartext);
  let n = 0;

  const stueck = klartextStuecke(ziel, spans);

  let letzte = 0, m;
  PH_RE.lastIndex = 0;
  while ((m = PH_RE.exec(text)) !== null) {
    if (m.index > letzte) stueck(text.slice(letzte, m.index));
    let sp = nach[m[0]];
    if (!sp && reihe.length) {
      // Nur nehmen, wenn das Tag passt — sonst lieber ohne Zusatz einfaerben
      // als mit einer falschen Quelle.
      const kandidat = reihe[n];
      if (kandidat && kandidat.tag === typOf(m[0])) { sp = kandidat; n++; }
    }
    ziel.append(platzhalter(m[0], sp));
    letzte = m.index + m[0].length;
  }
  if (letzte < text.length) stueck(text.slice(letzte));
}

export { knopftippEinrichten, maskiertSetzen, platzhalter, rolltUm, tippWeg, zeichneMaskiert };
