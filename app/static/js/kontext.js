/* MASCHERA, Oberflaeche: Spalte 2: der maskierte Text, Tooltips und das Kontextmenue als Korrekturweg, Vokabular, Hinweise, Beschriftung, 05.
 *
 * Teil von `app/static/js/`; Reihenfolge und Begruendung in
 * `grund.js` und `index.html`.
 */

"use strict";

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
  // der Tooltip nur, wodurch und wie sicher (Feedback 20.10.2026).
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
  const weg = () => {
    clearTimeout(uhr);
    tipp.hidden = true;
    if (!ziel) return;
    const alt = ziel.getAttribute("data-titel");
    ziel.removeAttribute("data-titel");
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
  // Rahmen (Feedback 18.10.2026): sonst sieht «erkannt und stehen gelassen»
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
 * Darstellung in 02 und, seit 2.1, in der Vorschau von 03 (Feedback
 * 21.10.2026: «genau gleiche Optik»). Nur `textContent` und Elemente.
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

/* ========================================================================
 * Kontextmenue — der Korrekturweg
 *
 * **Ohne ihn muss der Anwender jedes Leck und jede Uebermaskierung
 * hinnehmen.** Die Oberflaeche zeigt, was die Kette gefunden hat, und
 * laesst sich hier widersprechen.
 *
 * **Korrekturen leben NUR im Browser.** Sie aendern `z.antwort` und das
 * Woerterbuch, gehen aber nie an den Server zurueck — es gibt keinen
 * Endpunkt dafuer, und es soll keinen geben. Ein neuer Maskierlauf
 * verwirft sie. Das ist der Preis dafuer, dass der Server zustandslos
 * bleibt und ein Dokument zur Zeit verarbeitet.
 * ====================================================================
 */

/* Was der Rechtsklick meint: eine Auswahl, sonst das Wort darunter.
 *
 * **Knoten und Versatz muessen aus DERSELBEN Quelle stammen.** Wer den
 * Versatz von `caretPositionFromPoint` nimmt und den Knoten selbst raet,
 * bekommt einen Versatz in einen anderen Text — das Menue nennt dann ein
 * Wort, auf das der Zeiger nie stand, und die Maske landet falsch.
 *
 * Eine Auswahl schlaegt alles, und das loest mehrteilige Namen mit:
 * «Maschera Immobilien AG» ist ein ORG und drei Woerter — markieren,
 * rechtsklicken, Tag waehlen. Ohne Auswahl bekaeme man nur «Immobilien».
 */
/* `x`/`y` sind der KLICKPUNKT und optional.
 *
 * Das Wort aus `window.getSelection` zu lesen setzt voraus, dass ein
 * Rechtsklick die Einfuegemarke bewegt — das ist Browserverhalten und keine
 * Zusage der Norm. Der Klickpunkt ist die verlaesslichere Quelle; die Marke
 * bleibt Rueckfall.
 *
 * `caretRangeFromPoint` ist Chromium, `caretPositionFromPoint` die Norm
 * und Firefox. Beide sind da, wo sie gebraucht werden.
 */
/* Was ein Wort begrenzt. EINE Quelle — der maskierte Text und die Felder
 * teilen sie sich, sonst zerfaellt «dasselbe Wort» in zwei Auslegungen. */
const WORTGRENZE = /[\s.,;:!?()\[\]{}"'«»<>\/\\]/;

/* Die Wortgrenzen um eine Stelle in einer Zeichenkette. */
function wortgrenzen(text, pos) {
  let a = Math.max(0, Math.min(pos, text.length)), b = a;
  while (a > 0 && !WORTGRENZE.test(text[a - 1])) a--;
  while (b < text.length && !WORTGRENZE.test(text[b])) b++;
  return [a, b];
}

function auswahlOderWort(x, y) {
  const sel = window.getSelection && window.getSelection();
  if (!sel) return null;

  // Eine echte Auswahl schlaegt alles — der Anwender hat gesagt, was er
  // meint.
  if (!sel.isCollapsed) {
    const gewaehlt = String(sel).trim();
    if (gewaehlt) return gewaehlt;
  }

  // Sonst das Wort unter dem Zeiger, an Wortgrenzen. Der Klickpunkt zuerst,
  // die Einfuegemarke als Rueckfall.
  let knoten = null, versatz = 0;
  if (typeof x === "number" && typeof y === "number") {
    if (document.caretRangeFromPoint) {
      const r = document.caretRangeFromPoint(x, y);
      if (r) { knoten = r.startContainer; versatz = r.startOffset; }
    } else if (document.caretPositionFromPoint) {
      const pos = document.caretPositionFromPoint(x, y);
      if (pos) { knoten = pos.offsetNode; versatz = pos.offset; }
    }
  }
  if (!knoten || knoten.nodeType !== 3) {
    knoten = sel.anchorNode;
    versatz = sel.anchorOffset;
  }
  if (!knoten || knoten.nodeType !== 3) return null;
  const text = knoten.nodeValue || "";
  const [a, b] = wortgrenzen(text, versatz);
  const wort = text.slice(a, b).trim();
  return wort || null;
}

/* Die Sinnbilder im Feldmenue. Inline gezeichnet, kein Nachladen von
 * aussen — und ueber `createElementNS`, damit kein `innerHTML` noetig ist.
 * Strichstil wie ueberall sonst: 24x24, keine Fuellung, `currentColor`.
 * Einfarbig: das Tagmenue darunter traegt farbige Punkte, und der
 * Unterschied zwischen den zwei Teilen soll sichtbar bleiben.
 */
/* Die Zeichen des Burgermenues — dieselbe Familie wie die ganze
 * Oberflaeche: `viewBox="0 0 24 24"`, Strich, runde Enden, kein Fuellen.
 *
 * Fuer den Quellcode spitze Klammern und kein Firmenlogo: ein gefuelltes
 * Logo fiele aus der Strichfamilie heraus und waere eine fremde Marke in
 * einem Werkzeug, das sonst nur seine eigene traegt.
 *
 * Welcher Eintrag welches Zeichen bekommt, steht in `adressen.json` —
 * dort, wo der Eintrag selbst definiert wird.
 */
const MENUEBILDER = {
  // Kasten mit Pfeil hinaus
  hinaus: ["M15 3h6v6", "M10 14 21 3",
           "M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"],
  // Aufgeschlagenes Buch — «Willkommen»
  buch: ["M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2Z",
         "M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7Z"],
  // Fragezeichen im Kreis
  // Mauszeiger: die Anleitung zum Rechtsklick (seit 25.11.2026)
  zeiger: ["M4 3l7 17 2.5-7.5L21 10Z", "m13.5 13.5 5 5"],
  frage: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z",
          "M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3", "M12 17h.01"],
  // Globus
  globus: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z", "M3 12h18",
           "M12 3a15 15 0 0 1 0 18", "M12 3a15 15 0 0 0 0 18"],
  // Pfeil auf eine Linie
  herunter: ["M12 3v13", "m7 11 5 5 5-5", "M4 21h16"],
  // Spitze Klammern
  code: ["m8 8-5 4 5 4", "m16 8 5 4-5 4", "m14 4-4 16"],
  // Waage
  waage: ["M12 3v18", "M5 7h14", "M7 7 4 14h6L7 7Z", "M17 7l-3 7h6l-3-7Z",
          "M8 21h8"],
  // Briefumschlag
  brief: ["M4 5h16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Z",
          "m3 7 9 6 9-6"],
  // Blatt mit Zeilen — «Versionshinweise» (seit 2.5)
  notiz: ["M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9Z",
          "M14 3v6h6", "M8 13h8", "M8 17h5"],
  // Kreispfeil — «Nach Updates suchen»
  kreispfeil: ["M21 12a9 9 0 1 1-2.6-6.4", "M21 3v6h-6"],
  // Kaefer — «Fehler melden». Rumpf, Fuehler, sechs Beine.
  kaefer: ["M12 20a6 6 0 0 0 6-6v-3a6 6 0 0 0-12 0v3a6 6 0 0 0 6 6Z",
           "M9 7V6a3 3 0 1 1 6 0v1", "M12 20v-9",
           "M6 13H2", "M22 13h-4",
           "M3 5a4 4 0 0 0 3.5 4", "M21 5a4 4 0 0 1-3.5 4",
           "M3 21a4 4 0 0 1 3.5-4", "M21 21a4 4 0 0 0-3.5-4"],
};

/* Die Zeichen an den Knoepfen — eine Quelle. Jede Bedienung traegt ein
 * Zeichen; es hilft, sich Dinge zu merken.
 *
 * Die Zeichnung steht einmal hier, gesetzt wird sie ueber
 * `zeichenSinnbild` — derselbe Weg wie bei `MENUEBILDER` und `SINNBILDER`.
 * `test_oberflaeche` Punkt 75 verlangt, dass jeder beschriftete Knopf
 * eines traegt.
 */
const KNOPFBILDER = {
  // Diskette — Speichern.
  speichern: ["M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2Z",
              "M17 21v-8H7v8", "M7 3v5h8"],
  // Pulslinie — «antwortet dort etwas?». Nicht die Lupe: gesucht wird
  // nichts, es wird eine Verbindung geprueft. Ein Zeichen wird in DER Groesse
  // beurteilt, in der es steht (15 px), nicht in der, in der man es zeichnet.
  pruefen: ["M3 12h4l2.5-7 5 14 2.5-7h4"],
  // Kreispfeil: speichern und neu starten
  neustart: ["M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8", "M3 3v5h5"],
  // Pluszeichen im Kreis — «einer mehr». Das nackte Plus traegt schon
  // «+ Neu»; der Kreis unterscheidet die beiden auf einen Blick.
  hinzufuegen: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z",
                "M12 8v8", "M8 12h8"],
  // Kreuz — schliessen. Dieselbe Form wie das X der Einseiten.
  schliessen: ["M18 6 6 18", "m6 6 12 12"],
  // Halbe Sonne, halber Mond — «automatisch», das System entscheidet.
  automatisch: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18Z",
                "M12 3a9 9 0 0 0 0 18Z"],
  // Sonne
  hell: ["M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10Z", "M12 2v2", "M12 20v2",
         "m4.9 4.9 1.4 1.4", "m17.7 17.7 1.4 1.4", "M2 12h2", "M20 12h2",
         "m6.3 17.7-1.4 1.4", "m19.1 4.9-1.4 1.4"],
  // Mond
  dunkel: ["M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"],
  // Winkel: Rubrik auf- und zuklappen, wie die Pfeile im Kopf
  runter: ["m6 9 6 6 6-6"],
  hoch: ["m18 15-6-6-6 6"],
};

const SINNBILDER = {
  // Schere
  ausschneiden: ["M6 3v10", "M6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z",
                 "M18 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z",
                 "M18 3 8.1 16.4", "M6 3l9.9 13.4"],
  // Zwei Blaetter, wie beim Knopf «Kopieren» im Feld
  kopieren: ["M9 9h11v11H9z",
             "M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"],
  // Klemmbrett
  einfuegen: ["M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2",
              "M9 2h6a1 1 0 0 1 1 1v2a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1Z"],
};

function zeichenSinnbild(name, karte) {
  const NS = "http://www.w3.org/2000/svg";
  const s = document.createElementNS(NS, "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  // Eine GRUNDGROESSE. Ohne sie hat das Zeichen nur, was eine CSS-Regel ihm
  // gibt — und wo die fehlt, steht der Knopf leer da (so am 16.10.2026 bei
  // «Entfernen» im Vokabular, erst auf dem Bildschirmfoto bemerkt). Eine
  // Regel im Stilblatt gewinnt weiter gegen das Attribut.
  s.setAttribute("width", "1em");
  s.setAttribute("height", "1em");
  s.setAttribute("fill", "none");
  s.setAttribute("stroke", "currentColor");
  s.setAttribute("stroke-width", "2");
  s.setAttribute("stroke-linecap", "round");
  s.setAttribute("stroke-linejoin", "round");
  s.setAttribute("aria-hidden", "true");
  for (const d of ((karte || SINNBILDER)[name] || [])) {
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", d);
    s.append(p);
  }
  return s;
}

/* Das Rechtsklickmenue in den Textfeldern.
 *
 * Es gibt es, weil pywebview `NoContextMenu` setzt: im eigenen Fenster kaeme
 * sonst gar keines, und Ctrl+V allein hilft nur, wer die Tastatur nimmt.
 *
 * Warum HIER gebaut und nicht in Qt: das volle Qt-Menue traegt «Zurueck»,
 * «Neu laden» und «Seitenquelltext» — genau danach soll dieses Fenster nicht
 * aussehen. Und ein eigenes Menue wirkt im Browser genauso, ohne zweiten
 * Weg fuer dieselbe Sache.
 */
function zeichneFeldKontext(x, y, feld) {
  const menu = $("kontext");
  const st = t();
  menu.replaceChildren();
  // Drei feste Eintraege — hier rollt nie etwas, also auch kein Streifen.
  menu.classList.remove("tagmenu");
  z.kontext = null;

  // Ohne Auswahl das Wort unter der Einfuegemarke NEHMEN UND MARKIEREN.
  // Im eigenen Fenster laesst sich mit der Maus nicht immer markieren; dann
  // bestimmt der Klick das Wort, und die gesetzte Markierung SAGT, welches es
  // ist.
  let a = feld.selectionStart || 0;
  let b = feld.selectionEnd || 0;
  if (b <= a) {
    const [wa, wb] = wortgrenzen(feld.value, a);
    if (wb > wa) {
      a = wa; b = wb;
      feld.setSelectionRange(a, b);
    }
  }
  const markiert = b > a;

  const eintrag = (text, aktiv, tu, sinnbild) => {
    const k = el("button");
    k.type = "button";
    k.disabled = !aktiv;
    const marke = el("span", "marke");
    if (sinnbild) marke.append(zeichenSinnbild(sinnbild));
    k.append(marke, document.createTextNode(text));
    if (aktiv) k.addEventListener("click", async () => {
      kontextSchliessen();
      await tu();
    });
    menu.append(k);
  };

  eintrag(st.kAusschneiden, markiert, async () => {
    const w = feld.value.slice(a, b);
    try { await navigator.clipboard.writeText(w); } catch (e) { return; }
    feldSetzen(feld, feld.value.slice(0, a) + feld.value.slice(b), a);
  }, "ausschneiden");
  eintrag(st.kKopieren, markiert, async () => {
    try { await navigator.clipboard.writeText(feld.value.slice(a, b)); }
    catch (e) { /* verweigert — nichts vortaeuschen */ }
  }, "kopieren");
  eintrag(st.kEinfuegen, true, async () => {
    let w = "";
    try { w = await navigator.clipboard.readText(); }
    catch (e) {
      // ⚠️ Kein stilles Nichts. Firefox gibt die Zwischenablage nicht
      // heraus, und dann ist Ctrl+V der Weg — das gehoert gesagt.
      meldeVok(st.einfuegenHinweis);
      return;
    }
    feldSetzen(feld, feld.value.slice(0, a) + w + feld.value.slice(b),
               a + w.length);
  }, "einfuegen");

  menu.hidden = false;
  menu.style.left = "0px";
  menu.style.top = "0px";
  // ⚠️ Die Breite zuruecksetzen. Beide Menues teilen sich DASSELBE Element;
  // das Tagmenue nagelt sie fest, und ohne diese Zeile erbte das Feldmenue
  // die Breite des zuletzt geoeffneten Tagmenues.
  menu.style.width = "";
  const r = menu.getBoundingClientRect();
  menu.style.left = Math.max(8, Math.min(x, window.innerWidth - r.width - 8))
    + "px";
  menu.style.top = Math.max(8, Math.min(y, window.innerHeight - r.height - 8))
    + "px";
}

/* Ist hier ein Schreibfeld — und welches?
 *
 * `closest()` waere kuerzer, aber die Pruefung fuehrt eine strenge
 * Attrappe, in der nicht jedes Element es kennt. Selbst hochlaufen traegt
 * ueberall.
 *
 * `password` ist ausdruecklich NICHT dabei: das Menue kann kopieren, und
 * ein Kennwort gehoert nicht in die Zwischenablage. `checkbox`, `radio`
 * und `file` haben nichts zu markieren.
 */
const SCHREIBARTEN = ["text", "search", "url", "email", "tel", "number"];

function schreibfeld(ziel) {
  let k = ziel;
  for (let tiefe = 0; k && tiefe < 8; tiefe++) {
    const tag = String(k.tagName || "").toUpperCase();
    if (tag === "TEXTAREA") return (k.disabled || k.readOnly) ? null : k;
    if (tag === "INPUT") {
      const art = String(k.type || "text").toLowerCase();
      if (!SCHREIBARTEN.includes(art)) return null;
      return (k.disabled || k.readOnly) ? null : k;
    }
    k = k.parentNode || null;
  }
  return null;
}

/* Ein Feld aendern und dabei melden, dass es sich geaendert hat. Ohne das
 * `input`-Ereignis merkt die Oberflaeche nichts — der Knopf «Maskieren»
 * bliebe grau, obwohl Text dasteht. */
function feldSetzen(feld, wert, marke) {
  feld.value = wert;
  // ⚠️ Den Fokus ZURUECKGEBEN. Der Klick auf den Menueeintrag hat ihn
  // mitgenommen, und `kontextSchliessen()` versteckt danach das Element, in
  // dem er sitzt — die Einfuegemarke landet auf `<body>`. Wer im Feld
  // weiterschreiben will, muss erst wieder hineinklicken. `focus()` VOR dem
  // Setzen der Marke: ein Feld, das den Fokus bekommt, richtet sie sonst
  // selbst neu aus.
  feld.focus();
  feld.selectionStart = feld.selectionEnd = marke;
  feld.dispatchEvent(new Event("input", { bubbles: true }));
}

/* Hat das Bearbeiten einen Platzhalter zerschlagen?
 *
 * ⚠️ NUR UNBEKANNTE werden gemeldet, nicht fehlende. Einen Platzhalter zu
 * LOESCHEN ist erlaubt — genau dafuer ist das Bearbeiten da, wenn etwas
 * faelschlich maskiert wurde. Aber ein `[FULLNAM_1]` mit Tippfehler ist
 * kein Platzhalter mehr: er bleibt am Ende stehen, im fertigen Text, und
 * sieht dort aus wie eine Maskierung, die gewirkt hat.
 *
 * `POST /api/zurueckwandeln` meldet denselben Fall am Ende noch einmal.
 * Hier ist er billiger zu beheben — der Anwender steht noch im Text.
 */
function pruefePlatzhalter() {
  if (!z.antwort) return;
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  if (!Object.keys(wb).length) return;
  const text = z.antwort.maskiert || "";
  const unbekannt = [];
  PH_RE.lastIndex = 0;
  let m;
  while ((m = PH_RE.exec(text)) !== null) {
    if (!(m[0] in wb) && !unbekannt.includes(m[0])) unbekannt.push(m[0]);
  }
  if (unbekannt.length) {
    meldeVok(t().phUnbekannt.replace("{liste}", unbekannt.join(", ")));
  }
}

function kontextSchliessen() {
  z.kontext = null;
  z.kontextSuche = "";
  $("kontext").hidden = true;
}

/* Eine neue Nummer fuer ein Tag — die naechste freie ueber das ganze
 * Dokument. Derselbe Wert traegt denselben Platzhalter; eine Nummer zweimal
 * zu vergeben hiesse, zwei verschiedene Werte beim Zurueckwandeln zu
 * verwechseln.
 */
function naechsterPlatzhalter(tag) {
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  const benutzt = new Set(Object.keys(wb));
  for (const sp of ((z.antwort && z.antwort.spans) || [])) {
    if (sp.platzhalter) benutzt.add(sp.platzhalter);
  }
  let n = 1;
  while (benutzt.has(`[${tag}_${n}]`)) n++;
  return `[${tag}_${n}]`;
}

/* Maske entfernen: Platzhalter im Text durch den Originalwert ersetzen. */
function maskeEntfernen(ph) {
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  const wert = wb[ph];
  if (wert === undefined) return false;
  z.antwort.maskiert = z.antwort.maskiert.split(ph).join(wert);
  delete z.antwort.woerterbuch[ph];
  z.antwort.spans = (z.antwort.spans || [])
    .filter((sp) => sp.platzhalter !== ph);
  return true;
}

/* Einen Wert maskieren, der bisher im Klartext stand. */
function wertMaskieren(wert, tag) {
  if (!z.antwort || !wert) return false;
  const ph = naechsterPlatzhalter(tag);
  if (!z.antwort.maskiert.includes(wert)) return false;

  // Nur an WORTGRENZEN ersetzen. Jedes Vorkommen der Zeichenkette zu
  // ersetzen traefe «Damen» auch in «Sehr geehrte Damen», und ein kurzer Wert
  // wie «AG» oder «Bern» schluege mitten in anderen Woertern zu.
  //
  // ALLE passenden Vorkommen bleiben richtig: derselbe Wert an anderer Stelle
  // im Klartext waere ein Leck, und genau dafuer gibt es `propagation` in der
  // Kette. Von Hand darf es nicht schlechter sein.
  const eck = wert.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const muster = new RegExp("(?<![\\p{L}\\p{N}])" + eck
                            + "(?![\\p{L}\\p{N}])", "gu");
  // NUR im Klartext zwischen den Platzhaltern. `[`, `_` und `]` sind keine
  // Buchstaben: eine Hausnummer «1» traf sonst die Nummer in [FULLNAME_1],
  // und «ORG» den Namen in [ORG_1] (Gegenpruefung 28.11.2026).
  const teile = z.antwort.maskiert.split(/(\[[A-Za-z][A-Za-z0-9_]*_\d+[a-z]*\])/);
  let getroffen = false;
  for (let i = 0; i < teile.length; i += 2) {
    muster.lastIndex = 0;
    if (muster.test(teile[i])) {
      getroffen = true;
      muster.lastIndex = 0;
      teile[i] = teile[i].replace(muster, ph);
    }
  }
  if (!getroffen) return false;
  z.antwort.maskiert = teile.join("");
  z.antwort.woerterbuch = z.antwort.woerterbuch || {};
  z.antwort.woerterbuch[ph] = wert;
  z.antwort.spans = z.antwort.spans || [];
  z.antwort.spans.push({
    tag: tag, platzhalter: ph, quelle: "manuell", vertrauen: null,
    bspd: !!(z.tags[tag] || {}).bspd, start: null, end: null,
  });
  return true;
}

/* Das Tag einer bestehenden Maske wechseln. */
function tagWechseln(ph, neuTag) {
  // Pflicht-Tag der IT nur in einen anderen Pflicht-Tag (D3).
  if (istPflicht(ph) && !istPflicht(`[${neuTag}_1]`)) return false;
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  const wert = wb[ph];
  if (wert === undefined) return false;
  const neuPh = naechsterPlatzhalter(neuTag);
  z.antwort.maskiert = z.antwort.maskiert.split(ph).join(neuPh);
  delete z.antwort.woerterbuch[ph];
  z.antwort.woerterbuch[neuPh] = wert;
  z.antwort.spans = (z.antwort.spans || []).map((sp) =>
    sp.platzhalter === ph
      ? { ...sp, tag: neuTag, platzhalter: neuPh, quelle: "manuell",
          vertrauen: null, bspd: !!(z.tags[neuTag] || {}).bspd }
      : sp);
  return true;
}

/* Das Menue zeichnen. */
function zeichneKontext(x, y, lage, lageBehalten) {
  tippWeg();
  const menu = $("kontext");
  const st = t();
  menu.replaceChildren();
  // Nur DIESES Menue bekommt den Rollbalkenstreifen und den Wisch-Horcher
  // (`verbinde.js`); das Feldmenue nimmt die Klasse gleich wieder weg.
  menu.classList.add("tagmenu");
  tagmenuWischAn();
  z.kontext = lage;

  const kopf = el("div", "kopf");
  kopf.append(el("div", "wert", lage.ph
    ? (z.antwort.woerterbuch[lage.ph] || lage.ph) : lage.wort));
  kopf.append(el("div", "unter", lage.ph
    ? lage.ph + " · " + ((st.maskiertDurch || {})[lage.quelle] || st.maskiertSonst)
    : st.nichtMaskiert));
  // Dass ein anderes Tag den Typ aendert, sah niemand (Feedback 25.11.2026).
  if (lage.ph) kopf.append(el("div", "unter typhinweis", st.typHinweis));
  menu.append(kopf);

  let weg = null;
  if (lage.ph) {
    weg = el("button", "entfernen");
    weg.type = "button";
    // Dasselbe Kreuz wie im Vokabular (seit 2.1), kein Schriftzeichen.
    const kreuz = el("span", "marke kreuz");
    kreuz.append(zeichenSinnbild("schliessen", KNOPFBILDER));
    weg.classList.add("mit-kreuz");
    weg.append(kreuz, document.createTextNode(st.maskeWeg));
    if (istPflicht(lage.ph)) {
      weg.disabled = true;
      weg.title = t().pflichtHinweis;
    }
    weg.addEventListener("click", () => handlungEntfernen(lage));
  }

  const eintrag = (tag) => {
    const meta = z.tags[tag] || {};
    const b = el("button", "tagwahl");
    b.type = "button";
    // Drei Zeichen, drei Aussagen — nie zwei gleichzeitig, sonst wird die
    // Spalte unlesbar. Reihenfolge: gesetzt schlaegt bsPD schlaegt Pruefsumme.
    let marke = " ", klasse = "marke";
    if (lage.ph && typOf(lage.ph) === tag) { marke = "•"; klasse += " jetzt"; }
    else if (meta.bspd) { marke = "⚠"; klasse += " bspd"; }
    else if (meta.pruefsumme) { marke = "✓"; klasse += " pruef"; }
    b.append(el("span", klasse, marke));
    // Dieselben Farben wie die Plaketten im maskierten Text: wer `[ORG_1]`
    // sucht, sucht nach der Farbe, die er im Text gesehen hat.
    const c = farbe(tag);
    const punkt = el("i", "punkt");
    punkt.style.background = c[1];
    b.append(punkt);
    const name = el("span", "tagname", tag);
    name.style.color = c[2];
    b.append(name);
    if (meta.bezeichnung) b.append(el("span", "bez", meta.bezeichnung));
    // `CANTON` und alles andere `tag_only` bleibt ohnehin im Klartext. Ein
    // Eintrag, der sich anklicken laesst und nichts tut, ist schlechter als
    // einer, der sichtbar gesperrt ist. Das Feld heisst `aktion` (deutsch, wie
    // der Server es liefert).
    if (meta.aktion && meta.aktion !== "mask") {
      b.disabled = true;
      b.title = st.starrHinweis;
    } else if (lage.ph && istPflicht(lage.ph) && !istPflicht(`[${tag}_1]`)) {
      // Ein Pflicht-Platzhalter wird kein freier Tag: danach waere
      // «Entfernen» offen (Durchsicht 8.12.2026, D3).
      b.disabled = true;
      b.title = st.pflichtHinweis;
    } else {
      b.addEventListener("click", () => handlungTag(lage, tag, meta));
    }
    return b;
  };

  /* Suche (Feedback 20.10.2026): filtert nach Tag und Bezeichnung. Treffer
   * bleiben in ihren Gruppen, und jede Gruppe mit Treffern steht offen — wer
   * «adr» tippt, sieht die Anschrift und nicht eine neue, flache Liste.
   *
   * Das Menue zeichnet sich bei jedem Zeichen neu; das Feld bekommt danach
   * Fokus und Einfuegemarke zurueck.
   */
  const suche = (z.kontextSuche || "").trim().toLowerCase();
  const passt = (tag) => !suche || tag.toLowerCase().includes(suche)
    || ((z.tags[tag] || {}).bezeichnung || "").toLowerCase().includes(suche);
  const feld = document.createElement("input");
  feld.type = "search";
  feld.className = "tagsuche suchfeld";
  feld.id = "kontext-suche";
  feld.placeholder = st.suchen;
  feld.setAttribute("aria-label", st.suchen);
  feld.autocomplete = "off";
  feld.spellcheck = false;
  feld.value = z.kontextSuche || "";
  feld.addEventListener("input", () => {
    z.kontextSuche = feld.value;
    const pos = feld.selectionStart;
    zeichneKontext(x, y, lage, true);
    const neu = $("kontext-suche");
    if (neu) { neu.focus(); neu.setSelectionRange(pos, pos); }
  });
  // Enter nimmt den einzigen Treffer — sonst nichts.
  feld.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    const k = [...menu.querySelectorAll("button.tagwahl:not(:disabled)")];
    if (k.length === 1) { e.preventDefault(); k[0].click(); }
  });
  // «Maske entfernen» und die Suche auf EINER Zeile (Feedback 20.10.2026).
  // Ohne Platzhalter gibt es nichts zu entfernen; dann hat die Suche die
  // Zeile fuer sich.
  const werkzeile = el("div", "werkzeile");
  if (weg) werkzeile.append(weg);
  werkzeile.append(feld);
  menu.append(werkzeile);
  suchfeldMitKreuz(feld);
  // Nur die Gruppen rollen (seit 2.1): Kopf und Suche stehen fest, und der
  // Rollbalken laeuft nicht mehr ueber alles (Feedback 20.10.2026).
  const rollen = el("div", "tagrollen");
  menu.append(rollen);

  /* Gruppen, jede aufklappbar — auch «Häufig» (Feedback 20.10.2026).
   *
   * Die Reihenfolge ist die von `TAG_GRUPPEN`, nicht alphabetisch. Sie folgt
   * dem Dokument: Person, Herkunft, Anschrift, Erreichbarkeit — so sucht
   * jemand, der einen Brief vor sich hat.
   *
   * Jede Rubrik wird von Hand auf- und zugeklappt, und offene bleiben offen
   * (seit 2.1, Feedback 21.10.2026: wer eine zweite oeffnet und die erste
   * dabei verliert, kommt nicht mehr mit). Bis 2.0 war nur EINE offen.
   */
  const uebrig = new Set(Object.keys(z.tags));
  for (const g of Object.keys(TAG_GRUPPEN)) {
    for (const tag of TAG_GRUPPEN[g]) uebrig.delete(tag);
  }
  const zuletzt = zuletztTags().filter((x) => z.tags[x]);
  const gruppen = (zuletzt.length ? ["zuletzt"] : []).concat(
    ["haeufig"], Object.keys(TAG_GRUPPEN), uebrig.size ? ["rest"] : []);
  let treffer = 0;
  for (const g of gruppen) {
    const tags = (g === "zuletzt" ? zuletzt
                  : g === "haeufig" ? FREQUENT
                  : g === "rest" ? [...uebrig].sort()
                  : TAG_GRUPPEN[g]).filter((x) => z.tags[x] && passt(x));
    if (!tags.length) continue;
    treffer += tags.length;
    const offen = suche ? true
      : z.kontextOffen.has(g);
    // `aufgeklappt` und NICHT `offen`: die Klasse `.offen` gehoert der roten
    // Warnbox fuer nicht zugeordnete Platzhalter und traegt einen Rand, den der
    // Gruppenkopf sonst still miterbte.
    const kopfKnopf = el("button",
                         "gruppenkopf" + (offen ? " aufgeklappt" : ""));
    kopfKnopf.type = "button";
    kopfKnopf.setAttribute("aria-expanded", String(offen));
    kopfKnopf.dataset.gruppe = g;
    const pfeil = el("span", "pfeil");
    pfeil.append(zeichenSinnbild(offen ? "hoch" : "runter", KNOPFBILDER));
    kopfKnopf.append(document.createTextNode(
      g === "haeufig" ? st.haeufig : g === "zuletzt" ? st.zuletzt
        : ((st.gruppen || {})[g] || g)), pfeil);
    kopfKnopf.addEventListener("click", (e) => {
      e.stopPropagation();
      if (suche) return;
      if (offen) z.kontextOffen.delete(g);
      else z.kontextOffen.add(g);
      // Der Kopf bleibt unter der Maus (Feedback 21.10.2026): vorher seine
      // Lage merken, neu zeichnen, und den Rollbereich so stellen, dass der
      // Kopf wieder genau dort steht. Sonst begann die neue Liste bei
      // `scrollTop = 0`, und alles sprang.
      const vorher = kopfKnopf.getBoundingClientRect().top;
      const rollVorher = rollen.scrollTop;
      // Neu zeichnen an derselben Stelle — das Menue bleibt, wo es ist. Der
      // vierte Wert haelt die Lage fest.
      zeichneKontext(x, y, lage, true);
      const neuRollen = menu.querySelector(".tagrollen");
      const neuKopf = neuRollen && neuRollen.querySelector(
        '.gruppenkopf[data-gruppe="' + g + '"]');
      if (neuRollen && neuKopf) {
        neuRollen.scrollTop = rollVorher;
        neuRollen.scrollTop += neuKopf.getBoundingClientRect().top - vorher;
      }
    });
    rollen.append(kopfKnopf);
    if (offen) for (const tag of tags) rollen.append(eintrag(tag));
  }
  if (suche && !treffer) rollen.append(el("p", "keintreffer", st.keinTreffer));

  // Erst zeigen, dann einpassen — die Hoehe steht vorher nicht fest.
  menu.hidden = false;

  // Beim Aufklappen bewegt sich nichts. Zwei Ursachen, beide hier behandelt:
  //
  // 1. Die BREITE. Der Kasten misst sich an seinem Inhalt (`min-width`
  //    15.625rem bis `max-width` 18.75rem), und die Rubrikeintraege tragen
  //    laengere Bezeichnungen als die haeufigen. Deshalb steht die Breite
  //    fest, sobald das Menue offen ist.
  // 2. Die LAGE. `Math.min(x, innerWidth - breite - 8)` haelt den Kasten im
  //    Fenster — richtig beim Oeffnen, falsch beim Neuzeichnen: mit einer
  //    geaenderten Breite rutschte er mit.
  if (lageBehalten && z.kontextLage) {
    menu.style.left = z.kontextLage.x + "px";
    menu.style.top = z.kontextLage.y + "px";
    return;
  }
  menu.style.left = "0px";
  menu.style.top = "0px";
  menu.style.width = "";
  const r = menu.getBoundingClientRect();
  // Die Breite festnageln, BEVOR eine Rubrik sie veraendern kann — und zwar
  // auf die GROESSTE zulaessige, nicht auf die gerade gemessene. Sonst kuerzten
  // die laengeren Rubrikbezeichnungen mit Auslassungspunkten, obwohl Platz da
  // waere. Die Zahl kommt aus dem CSS — eine Quelle.
  const hoechst = parseFloat(getComputedStyle(menu).maxWidth);
  menu.style.width = (Number.isFinite(hoechst) ? hoechst
                                               : Math.ceil(r.width)) + "px";
  // NACH dem Festnageln neu messen, sonst ragte der breitere Kasten rechts
  // aus dem Fenster.
  const r2 = menu.getBoundingClientRect();
  const bx = Math.min(x, window.innerWidth - r2.width - 8);
  const by = Math.min(y, window.innerHeight - r2.height - 8);
  z.kontextLage = { x: Math.max(8, bx), y: Math.max(8, by) };
  menu.style.left = z.kontextLage.x + "px";
  menu.style.top = z.kontextLage.y + "px";
  // Mit der Maus gleich lostippen. Auf dem Handy nicht: dort schoebe die
  // Tastatur das halbe Menue aus dem Bild.
  if (typeof matchMedia === "function"
      && matchMedia("(pointer: fine)").matches) {
    feld.focus({ preventScroll: true });
  }
}

/* Pflicht-Tag der IT (seit 2.9.0): die Maske bleibt, auch von Hand. Der
 * Knopf «Entfernen» hob sie sonst ohne Rueckfrage auf, obwohl Einstellungen
 * und Server sie sperren (Gegenpruefung 8.12.2026, B10). */
function istPflicht(ph) {
  const liste = vorgaben().pflicht_tags || [];
  return liste.includes(typOf(ph));
}

async function handlungEntfernen(lage) {
  if (istPflicht(lage.ph)) {
    kontextSchliessen();
    return;
  }
  const meta = z.tags[typOf(lage.ph)] || {};
  // Bei besonders schuetzenswerten Daten nachfragen. Der Server verlangt
  // dieselbe Bestaetigung fuer `ohne` und die Vorlieben — von Hand darf sie
  // nicht fehlen, sonst ist sie ueber diesen Weg umgangen.
  if (meta.bspd && !(await frage(t().bspdWeg.replace("{}",
      typOf(lage.ph))))) {
    kontextSchliessen();
    return;
  }
  if (maskeEntfernen(lage.ph)) zeichne();
  kontextSchliessen();
}

/* «Zuletzt verwendet» (seit 25.11.2026): die fuenf zuletzt gesetzten Tags
 * ganz oben im Menue. Gemerkt werden nur Tagnamen, nie ein Wert, im
 * SITZUNGSspeicher (seit 2.5.1): der Katalog sagt «bis zum Neustart», und im
 * dauerhaften Speicher blieb etwa RELIGION liegen (Gegenpruefung 28.11.2026).
 * Fehlt er, ist die Gruppe eben leer.
 */
const ZULETZT_SPEICHER = "maschera.zuletztTags";
function zuletztTags() {
  try {
    const roh = JSON.parse(window.sessionStorage.getItem(ZULETZT_SPEICHER) || "[]");
    return Array.isArray(roh) ? roh.filter((x) => typeof x === "string").slice(0, 5) : [];
  } catch (e) { return []; }
}
function zuletztMerken(tag) {
  const neu = [tag].concat(zuletztTags().filter((x) => x !== tag)).slice(0, 5);
  try { window.sessionStorage.setItem(ZULETZT_SPEICHER, JSON.stringify(neu)); }
  catch (e) { /* kein Speicher: die Gruppe bleibt leer */ }
}

async function handlungTag(lage, tag, meta) {
  if (meta.bspd && !lage.ph
      && !(await frage(t().bspdSetzen.replace("{}", tag)))) {
    kontextSchliessen();
    return;
  }
  const ok = lage.ph ? tagWechseln(lage.ph, tag)
                     : wertMaskieren(lage.wort, tag);
  if (ok) { zuletztMerken(tag); zeichne(); }
  kontextSchliessen();
}

/* --- Spalte 2: Listen --------------------------------------------------- */

function plakette(tag) {
  const c = farbe(typOf(tag));
  const s = el("span", "pill", tag);
  s.style.background = c[0];
  s.style.border = "1px solid " + c[1];
  s.style.color = c[2];
  return s;
}


/* Platzhalter wie Menschen sie zaehlen: Typ nach Alphabet, dann die Zahl. */
function phVergleich(a, b) {
  return String(a).localeCompare(String(b), "de", { numeric: true });
}

function zeichneVokabular() {
  const s = t();
  const w = (z.antwort && z.antwort.woerterbuch) || {};
  const schluessel = Object.keys(w);

  // FILTER NACH GRUPPE (seit 2.0, Entwurf des UX-Architekten) statt einer
  // Plakette je Tag: «Alle» und je Gruppe ein Knopf mit Anzahl. Gezaehlt
  // werden die EINTRAEGE des Vokabulars, nicht die Fundstellen — der Filter
  // wirkt auf die Tabelle darunter.
  const jeGruppe = {};
  for (const ph of schluessel) {
    const g = GRUPPE_VON[typOf(ph)] || "rest";
    jeGruppe[g] = (jeGruppe[g] || 0) + 1;
  }
  if (z.vokFilter !== "alle" && !jeGruppe[z.vokFilter]) z.vokFilter = "alle";
  const leg = $("legende");
  leg.replaceChildren();
  const filterKnopf = (key, wort, n, probe) => {
    const b = el("button", "chip");
    b.type = "button";
    b.setAttribute("aria-pressed", String(z.vokFilter === key));
    const punkt = el("i");
    if (probe) punkt.style.background = farbe(probe)[2];
    b.append(punkt, document.createTextNode(wort + " "), el("b", null, String(n)));
    b.addEventListener("click", () => { z.vokFilter = key; zeichneVokabular(); });
    leg.append(b);
  };
  if (schluessel.length) {
    filterKnopf("alle", s.vokAlle, schluessel.length, null);
    for (const g of Object.keys(TAG_GRUPPEN).concat(["rest"])) {
      if (!jeGruppe[g]) continue;
      filterKnopf(g, (s.gruppen || {})[g] || g, jeGruppe[g],
                  (TAG_GRUPPEN[g] || [])[0]);
    }
  }
  // Die Suche erst ab elf Eintraegen (Feedback 20.10.2026: lange Listen
  // durchsuchbar). Bei einer Handvoll ist sie nur ein Feld mehr.
  const lang = schluessel.length > 10;
  $("vok-suche").classList.toggle("suchweg", !lang);
  const vh = $("vok-suche").parentElement;
  if (vh && vh.classList && vh.classList.contains("suchhuelle")) {
    vh.classList.toggle("suchweg", !lang);
  }
  $("vok-suche").placeholder = s.suchen;
  $("vok-suche").setAttribute("aria-label", s.suchen);
  if (!lang && z.vokSuche) {
    z.vokSuche = ""; $("vok-suche").value = ""; suchStand($("vok-suche"));
  }
  const suche = z.vokSuche.trim().toLowerCase();
  const ziel = $("vokabular-inhalt");
  ziel.replaceChildren();
  if (!schluessel.length) {
    ziel.append(el("p", "vokabular-leer",
      s.keinVokabular));
    return;
  }

  const tab = el("table", "vokabular");
  const kopf = el("tr");
  // Die vierte Spalte ohne sichtbare Ueberschrift: das spart Breite fuer den
  // Originalwert (Feedback 18.10.2026). Vorgelesen wird sie trotzdem, und das
  // Kreuz erklaert sich im Tooltip.
  const wegKopf = el("th", "vok-weg-kopf");
  wegKopf.setAttribute("aria-label", s.entfernen);
  kopf.append(el("th", null, s.spalteId), el("th", null, s.spalteWert),
              el("th", "vok-typ", s.spalteTyp), wegKopf);
  const thead = el("thead"); thead.append(kopf);
  const tbody = el("tbody");

  const spanZu = {};
  for (const sp of ((z.antwort && z.antwort.spans) || [])) {
    if (sp.platzhalter && !spanZu[sp.platzhalter]) spanZu[sp.platzhalter] = sp;
  }

  // Sortiert nach Platzhalter, nicht nach Fundreihenfolge — sonst springt
  // die Tabelle bei jedem Lauf, und man sucht Zeilen statt sie zu lesen.
  let treffer = 0;
  // Natuerlich sortiert: `_2` vor `_10` (Feedback 25.11.2026). Als Text
  // stand `DATE_10` vor `DATE_1`.
  for (const ph of schluessel.sort(phVergleich)) {
    const typ = typOf(ph);
    if (z.vokFilter !== "alle" && (GRUPPE_VON[typ] || "rest") !== z.vokFilter) continue;
    // Gesucht wird in Platzhalter, Originalwert und Typ.
    if (suche && !(ph + " " + w[ph] + " " + typ).toLowerCase().includes(suche)) continue;
    treffer++;
    const tr = el("tr");

    // DIESELBE Plakette wie im Text von 02, aus derselben Funktion: Farbe,
    // Schrift, Groesse und die Umrandung nach Herkunft koennen so nicht
    // auseinanderlaufen (Feedback 18.10.2026).
    const td1 = el("td");
    const marke = platzhalter(ph, spanZu[ph]);
    marke.dataset.ohneWert = "1";
    td1.append(marke);

    // Der Originalwert ist aenderbar. Wer beim Zurueckwandeln einen anderen
    // Wert einsetzen will — etwa einen bewusst erfundenen —, soll das hier tun
    // koennen. Geaendert wird nur die Anzeigekopie; der Server bekommt das
    // Woerterbuch erst beim Zurueckwandeln zu sehen.
    const td2 = el("td");
    const feld = document.createElement("input");
    feld.value = w[ph];
    feld.spellcheck = false;
    // Ein Name fuer Bildschirmleser (Gegenpruefung Gemini G34): die Spalte
    // allein sagt nicht, zu welchem Platzhalter das Feld gehoert.
    feld.setAttribute("aria-label", ph + " · " + s.spalteWert);
    feld.addEventListener("change", (e) => {
      z.antwort.woerterbuch[ph] = e.target.value;
    });
    td2.append(feld);

    // Der Typ im selben Stil, eine Stufe kleiner (`.ph-typ`): nur Auskunft.
    // Gestapelt ausgeblendet (`.vok-typ`), dann steht er nur in der ID.
    const td3 = el("td", "vok-typ");
    const art = platzhalter(ph, spanZu[ph]);
    art.textContent = typ;
    art.classList.add("ph-typ");
    art.dataset.ohneWert = "1";
    td3.append(art);

    // Entfernen von HIER aus, nicht nur ueber das Klappmenue in 02: bei einem
    // grossen Dokument mit viel Uebermaskierung ist die Tabelle der Ort, an
    // dem man sie sieht. Derselbe Weg wie «Maske entfernen» — der Platzhalter
    // verschwindet im GANZEN Dokument, der Originalwert steht wieder da.
    // Ohne Rueckfrage (Entscheid 16.10.2026): gesendet wird erst, wenn in 03
    // von Hand kopiert wird, und ein Fehlklick ist im Text sichtbar.
    const td4 = el("td");
    const weg = el("button", "imfeld nurbild loeschen vok-weg");
    weg.type = "button";
    weg.title = s.vokWeg.replace("{}", ph);
    weg.setAttribute("aria-label", ph + " · " + s.entfernen);
    weg.append(zeichenSinnbild("schliessen", KNOPFBILDER));
    // Ueber denselben Weg wie das Kontextmenue: bei besonders
    // schuetzenswerten Daten mit Rueckfrage (Gegenpruefung 28.11.2026).
    if (istPflicht(ph)) {
      weg.disabled = true;
      weg.title = t().pflichtHinweis;
    }
    weg.addEventListener("click", () => { handlungEntfernen({ ph: ph }); });
    td4.append(weg);

    // Rechtsklick auf ID und Typ (Feedback 25.11.2026): dasselbe Menue wie
    // im maskierten Text, mit «Typ ändern» und «Maske entfernen».
    for (const zelle of [marke, art]) {
      zelle.addEventListener("contextmenu", (e) => {
        e.preventDefault();
        zeichneKontext(e.clientX, e.clientY,
                       { ph: ph, quelle: (spanZu[ph] || {}).quelle });
      });
    }

    tr.append(td1, td2, td3, td4);
    tbody.append(tr);
  }
  tab.append(thead, tbody);
  ziel.append(tab);
  if (suche && !treffer) ziel.append(el("p", "vokabular-leer", s.keinTreffer));
}

function zeichneHinweise() {
  const ziel = $("hinweise");
  ziel.replaceChildren();
  const hs = (z.antwort && z.antwort.hinweise) || [];
  // Warnungen behalten ihre eigene Zeile. Die ruhigen Meldungen stehen auf
  // einer Zeile zusammen; ein roter Warnsatz zwischen Trennpunkten ginge dabei
  // unter.
  //
  // Der eigene Hinweis steht vor denen des Servers: er betrifft den Zustand
  // hier, nicht den letzten Lauf.
  if (z.vokMeldung) {
    ziel.append(el("p", "hinweis warnhinweis", z.vokMeldung));
  }
  // Der Dialog zeigt NUR, was entstand, waehrend er offen war — siehe
  // meldeVok(). Eine Meldung aus Bereich 03 oder 05 («Vorlage gespeichert»)
  // hat dort nichts verloren.
  //
  // `textContent`, nicht `hidden`: ein leerer Absatz nimmt keinen Platz, und
  // `hidden` haette die `display`-Falle aus Punkt 64 geoeffnet.
  $("einst-meldung").textContent = z.einstMeldung || "";

  const ruhig = [];
  for (const h of hs) {
    // Der Balken traegt den Satz schon; zweimal wird er zur Tapete.
    // Gefragt wird nach dem SCHLUESSEL, nicht nach dem Satzanfang.
    if (z.zustand && z.zustand.ohne_modell
        && hinweisSchluessel(h) === "ohne_modell") {
      continue;
    }
    ruhig.push(hinweisText(h));
  }
  // Die gemessene Dauer steht seit 2.1 im Kopf von 02, nicht mehr hier.
  // Die uebrigen ruhigen Hinweise stehen hinter dem Info-Zeichen im Kopf
  // und klappen auf Klick unter dem Kopf auf (Feedback 21.10.2026: «alle
  // Meldungen in den Header»). Warnungen oben bleiben immer sichtbar.
  // Das Trennzeichen ist `·` — dasselbe wie im Untertitel der Kopfzeile und
  // in der Fusszeile.
  const info = $("hinweise-info");
  info.classList.toggle("da", ruhig.length > 0);
  info.setAttribute("aria-expanded", String(!!z.hinweiseAuf));
  info.classList.toggle("aktiv", !!z.hinweiseAuf);
  if (ruhig.length && z.hinweiseAuf) {
    const zeile = ruhig.join(" · ");
    const p = el("p", "hinweis hinweiszeile");
    // Im Hinweis zu den Vorlieben traegt das Wort «Klartext» denselben
    // hellgrauen Rahmen wie die Stellen im Text darueber: so erklaert die
    // Zeile, was der Rahmen bedeutet (Feedback 18.10.2026).
    const wort = t().klartextWort;
    const i = hs.some((h) => hinweisSchluessel(h) === "vorlieben") && wort
      ? zeile.indexOf(wort) : -1;
    if (i < 0) {
      p.textContent = zeile;
    } else {
      p.append(document.createTextNode(zeile.slice(0, i)),
               el("span", "klartext-stelle", wort),
               document.createTextNode(zeile.slice(i + wort.length)));
    }
    ziel.append(p);
  }
}

/* --- Zeichnen ----------------------------------------------------------- */

function zeichneBeschriftung() {
  const s = t();
  document.documentElement.lang = z.sprache;
  meldungenNeuSetzen();
  $("titel-01").textContent = s.orig;
  $("titel-02").textContent = s.masked;
  $("titel-05").textContent = s.fertig;
  $("titel-03").textContent = s.prompt;
  $("titel-04").textContent = s.antwort;
  $("titel-vokabular").textContent = s.vokabular;
  // Kurz am Knopf, genau im Tooltip (Feedback 21.10.2026), wie in den
  // anderen Fuessen.
  $("vok-herunter-text").textContent = s.herunterladen;
  $("vok-hoch-text").textContent = s.hochladen;
  for (const [kid, satz] of [["knopf-vok-herunter", s.vokHerunter],
                             ["knopf-vok-hoch", s.vokHoch]]) {
    $(kid).title = satz;
    $(kid).setAttribute("aria-label", satz);
    $(kid).setAttribute("data-autotitel", "0");
  }
  $("vorlagen-filter").placeholder = s.tplSuchen;
  $("vorlagen-filter").setAttribute("aria-label", s.tplSuchen);
  $("vorlage-sichern-text").textContent = s.spalteSichern;
  // Der Tooltip sagt, was der Knopf tut, und warnt: wird die Spalte eng,
  // bleibt nur das Zeichen. Seit 3.0.0-test.57 (Meldung 19.12.2026) kurz:
  // «auf der Platte» sagte nicht, welche, und «Speichern» stand doppelt.
  $("knopf-vorlage-sichern").title = s.tplWarnung;
  $("spruch").textContent = s.spruch;
  // Auf einem Server waere «100% lokal» falsch: dort steht, was dort gilt
  // (Feedback 25.10.2026). `lokal` meldet `/api/zustand`.
  const lokal = auchLokal();
  $("lokalzeiger").textContent = lokal ? s.hundert : s.hundertS;
  $("lokalpille").title = lokal ? "" : s.hundertST;
  // Kurz und einzeilig im Feld, die Formate im Tooltip (Feedback 22.10.2026).
  $("ablage-text").textContent = s.dropN;
  $("ablage-gross-text").textContent = s.dropGross;
  if (!$("willkommen").hidden) zeichneWillkommen(0);
  if (!$("anleitung").hidden) zeichneAnleitung(0);
  $("ablage").title = s.dropT;
  // Zuletzt: erst stehen alle Beschriftungen, dann werden daraus die
  // Tooltips. Vorher gerufen traege der Tooltip die Sprache von vorhin.
  knopfTitelSetzen();
  $("leer-05").textContent = s.leer05;
  $("start-lage").textContent = s.laden;
  // Der Untertitel des Startbildschirms kommt aus `spruch1` und `spruch2`,
  // viersprachig. `el("br")` statt eines festen `<br>` im HTML: die zwei Saetze
  // sind zwei Schluessel.
  $("start-spruch").replaceChildren(
    document.createTextNode(s.spruch1), el("br"),
    document.createTextNode(s.spruch2));
  $("knopf-einstellungen").title = s.einst;
  $("neu-text").textContent = s.neu;
  $("neu-oben-text").textContent = s.neu; $("neu-unten-text").textContent = s.neuBeginnen;
  $("beispiel-text").textContent = s.beispiel;
  $("maskieren-text").textContent = z.laeuft ? s.laeuft : s.run;
  $("kopieren-text").textContent = s.kopieren;
  $("bearbeiten-text").textContent =
    z.bearbeiten ? s.bearbeitenFertig : s.bearbeiten;
  $("maskiert-feld").placeholder = s.bearbeitenHilfe;
  $("kopieren-orig-text").textContent = s.kopieren;
  // In Stuecke zerlegt, damit die Zeile nur ZWISCHEN den Aussagen bricht
  // und nie mitten in einer.
  //
  // EIN Schluessel bleibt es trotzdem. Die Zerlegung ist ABGELEITET (am « · »,
  // dem Trenner im Satz selbst) und nicht abgeschrieben: drei Schluessel je
  // Sprache waeren zwoelf Stellen fuer einen Satz.
  //
  // Ueber `createElement`, nicht `innerHTML` — die Regel kennt keine Ausnahme,
  // auch nicht fuer eigenen Text.
  const fussTeile = s.fussLinks.split(" · ");
  $("fuss-links").replaceChildren(...fussTeile.map((teil, i) =>
    el("span", "fuss-teil",
       // Ein geschuetztes Leerzeichen nach dem Punkt: das gewoehnliche am
       // Ende eines `inline-block` faellt weg, und es stand «MASCHERA
       // ·Verarbeitung» da (gesehen 20.10.2026).
       i < fussTeile.length - 1 ? teil + " ·\u00a0" : teil)));
  $("uebernahme-text").textContent = s.uebernahme; $("uebernahme-kurz").textContent = s.uebernahmeKurz;
  $("herunter-mask-text").textContent = s.textHerunter; $("reiter-text-wort").textContent = s.reiterText;
  $("reiter-vok-wort").textContent = s.vokabular;
  $("titel-02-gestapelt").textContent = $("titel-vok-gestapelt").textContent = s.maskierterText;
  $("herunter-final-text").textContent = s.herunterladen; $("einfuegen-antwort-text").textContent = s.einfuegen;
  // Seit 2.1 stehen diese Knoepfe im Fuss, oft nur als Zeichen. Der Tooltip
  // sagt deshalb genau, WAS kopiert, geleert oder heruntergeladen wird
  // (Feedback 20.10.2026). Nach `knopfTitelSetzen()`, damit er gewinnt.
  for (const [kid, wort] of Object.entries(s.knopfTipps || {})) {
    const k = $(kid);
    if (!k) continue;
    k.title = wort;
    k.setAttribute("aria-label", wort);
    k.setAttribute("data-autotitel", "0");
  }
  $("final-kopieren-text").textContent = s.finalKopieren;
  for (const id of ["leeren-orig-text", "leeren-final-text",
                    "leeren-antwort-text"]) {
    $(id).textContent = s.leerenA;
  }
  $("leeren-prompt-text").textContent = s.spalteLeeren;
  $("titel-hinaus").textContent = s.hinausT;
  $("titel-prompt").textContent = s.promptT;
  grossKnoepfeZeichnen();
  $("hinweise-info").title = s.hinweiseInfo;
  $("hinweise-info").setAttribute("aria-label", s.hinweiseInfo);
  // Bereich 01: auch der Platzhalter eines Textfelds wird uebersetzt. Punkt
  // 60 prueft den Text von Elementen UND ihre Platzhalter-Attribute.
  $("orig").placeholder = s.origPlatz;
  $("prompt").placeholder = s.promptPlatz;
  $("kopieren-prompt-text").textContent = s.spalteKopieren;
  $("einst-titel").textContent = s.einstT;
  $("einst-suche").placeholder = s.suchen;
  $("sprachwahl").setAttribute("aria-label", s.spracheW);
  $("einst-suche").setAttribute("aria-label", s.suchen);
  // Die Zeichen an den nachgeruesteten Knoepfen. Sie kommen hierher und
  // nicht ins HTML, weil `KNOPFBILDER` die eine Quelle ist. Gesetzt wird
  // EINMAL: `zeichneBeschriftung()` laeuft bei jedem Sprachwechsel, und ein
  // zweiter Aufruf haengte ein zweites Zeichen an.
  for (const [kennung, bild] of [["knopf-regeln-speichern", "speichern"],
                                 ["knopf-dienst-neu", "hinzufuegen"],
                                 ["knopf-schluessel-kopieren", "kopieren"],
                                 ["knopf-schluessel-neu", "neustart"],
                                 ["knopf-dienste-vorgabe", "neustart"],
                                 ["knopf-seite-zu", "schliessen"],
                                 ["knopf-einst-abbrechen", "schliessen"]]) {
    const k = $(kennung);
    if (!k.querySelector("svg")) {
      k.prepend(zeichenSinnbild(bild, KNOPFBILDER));
    }
  }
  $("einst-zu-text").textContent = s.einstZu;
  // Zwei Stuecke, damit der Knopf eine mittlere Stufe hat: eng zeigt er
  // Zeichen + «Speichern», ganz eng nur noch das Zeichen. Ein Satz, den man
  // an beliebiger Stelle zerschneidet, braeche in einer Sprache mit anderer
  // Wortstellung falsch — deshalb zwei Schluessel und nicht ein `split()`.
  $("einst-zu-rest").textContent = s.einstZuRest;
  $("einst-abbrechen-text").textContent = s.einstAbbrechen;
  $("schritte").setAttribute("aria-label", s.ablauf); $("ansicht-maske-text").textContent = s.ansichtMaske; $("ansicht-ki-text").textContent = s.ansichtKi;
  $("einst-darstellung-titel").textContent = s.darstellungT;
  $("einst-thema-hilfe").textContent = s.themaH;
  $("einst-thema-etikett").textContent = s.themaEtikett;
  // Der TEXT in den Span, das Zeichen davor — und nur einmal. Wer den
  // ganzen Knopf beschriebe, wuerfe das Zeichen bei jedem Sprachwechsel weg.
  //
  // Die Kennungen AUSGESCHRIEBEN und nicht zusammengesetzt: Punkt 60 und
  // Punkt 75 lesen den Quelltext und finden `"thema-" + stufe + "-text"`
  // nicht. Eine Wache, die den Quelltext liest, sieht nur, was auch
  // geschrieben steht.
  for (const [stufe, knopf, kennung, wort] of [
        ["automatisch", "thema-automatisch", "thema-automatisch-text",
         s.themaAuto],
        ["hell", "thema-hell", "thema-hell-text", s.themaHell],
        ["dunkel", "thema-dunkel", "thema-dunkel-text", s.themaDunkel]]) {
    const k = $(knopf);
    $(kennung).textContent = wort;
    if (!k.querySelector("svg")) {
      k.prepend(zeichenSinnbild(stufe, KNOPFBILDER));
    }
    k.title = wort;
  }
  $("einst-schrift-titel").textContent = s.schriftT;
  $("einst-schrift-hilfe").textContent = s.schriftH;
  $("einst-schriftart-etikett").textContent = s.schriftart;
  $("einst-schriftgroesse-etikett").textContent = s.schriftgroesse;
  $("einst-vorschau-etikett").textContent = s.vorschauE;
  $("einst-schriftprobe").textContent = s.schriftprobe;
  // Die Eintraege der Schriftwahl wechseln die Sprache mit. «IBM Plex» bleibt,
  // wie es ist: der Name der Hausschrift, in jeder Sprache derselbe.
  $("schriftart-serif").textContent = s.schriftSerif;
  $("schriftart-mono").textContent = s.schriftMono;
  $("einst-allgemein-titel").textContent = s.allgemeinT;
  $("einst-server-titel").textContent = s.serverT;
  $("einst-server-hilfe").textContent = s.serverH;
  $("einst-adresse-etikett").textContent = s.adresse;
  $("einst-port-etikett").textContent = s.port;
  zeichnePruefknopf();
  $("einst-dienste-titel").textContent = s.diensteT;
  $("einst-dienste-hilfe").textContent = s.diensteH;
  $("dienst-neu-text").textContent = s.hinzu;
  $("dienste-vorgabe-text").textContent = s.vorgabenZurueck;
  // `schliessen` und nicht `einstZu`: der Einstellungsdialog sagt
  // «Speichern & Schliessen», weil er speichert; ein Einseiter hat nichts zu
  // speichern.
  $("seite-zu-text").textContent = s.schliessen;
  $("fenster-wort").textContent = s.fensterWort;
  $("tray-wort").textContent = s.trayWort;
  $("widget-wort").textContent = s.widgetWort;
  beschrifteSchnittstelle(s);
  $("einst-fenster-hilfe").textContent = s.fensterHilfe;
  beschrifteRegeln(s);
  $("einpflegen04-text").textContent = s.einpflegen04;
  $("antwort04").placeholder = s.antwortPlatz;
  $("einst-dienste-fest").textContent = s.dienstFest;
  zeichneVorgabeHinweis();
}

/* Der Hinweis der IT (seit 2.9.0) steht in Bereich 01 ueber dem
 * Warnbereich, also auch ueber der Warnung «ohne Modell». Neu gezeichnet bei jedem
 * Sprachwechsel: der Satz kommt je Sprache aus `vorgaben.json`, sonst
 * englisch, sonst deutsch. Nur `textContent` und ein echter Verweis; die
 * Adresse hat der Server auf `https` geprueft.
 */
function zeichneVorgabeHinweis() {
  const b = $("vorgabe-hinweis");
  b.replaceChildren();
  const v = vorgaben();
  const h = v.hinweis || {};
  const satz = h[z.sprache] || h.en || h.de || Object.values(h)[0] || "";
  b.hidden = !satz;
  if (!satz) return;
  b.append(zeichenSinnbild("notiz", MENUEBILDER));
  const text = el("p", null);
  text.append(el("strong", null, t().vorgabeIt), document.createTextNode(" " + satz));
  if (v.hinweis_link) {
    const a = el("a", null, t().vorgabeMehr);
    a.href = v.hinweis_link;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    text.append(document.createTextNode(" "), a);
  }
  b.append(text);
}

/* Was hinausgeht, wird hier gebaut und angezeigt — nicht erst beim
 * Kopieren. Die Leckrate ist nicht null; deshalb muss der ausgehende Text
 * sichtbar sein, BEVOR er die Zwischenablage erreicht. Das ist der ganze
 * Grund, warum es diesen Bereich gibt.
 *
 * Und er fuellt sich NICHT von selbst: es braucht den Klick auf «Uebernahme
 * in Prompt». Wer nicht uebernommen hat, kopiert auch nichts vom Dokument —
 * `ausgehend` traegt dann nur den Prompt.
 */
function uebernommenerText() {
  return (z.uebernommen && z.antwort && z.antwort.maskiert) || "";
}

function ausgehend() {
  const anhang = uebernommenerText();
  if (!anhang) return z.prompt || "";
  return (z.prompt ? z.prompt + "\n\n" : "")
       + "———— " + t().trenner + " ————\n" + anhang;
}

function zeichneHinaus() {
  const s = t();
  $("b03").classList.toggle("vorschau-zu", !z.hinausAuf);
  $("hinaus-klappe").setAttribute("aria-expanded", String(!!z.hinausAuf));
  const zeichen03 = $("uebernahme-zeichen");
  // Leer: blasser Balken mit leerem Kreis. Nach der Uebernahme dreht es
  // kurz, dann steht ein schwarzer Haken und der Balken ist voll gesetzt.
  $("hinaus-klappe").classList.toggle("leer", !z.uebernommen);
  zeichen03.classList.toggle("dreht", z.uebernahmeLaeuft);
  zeichen03.classList.toggle("fertig", z.uebernommen && !z.uebernahmeLaeuft);
  // Was die Uebernahme bedeutet, steht im Balken selbst (Feedback
  // 25.11.2026): der Text in 03 ist keine Kopie, er folgt 02.
  // Lang und kurz nebeneinander; welche steht, entscheidet die Breite des
  // Balkens (Container-Abfrage im CSS), nicht die des Fensters. Schmal brach
  // die lange Zeile um und schob den Pfeil aus dem Balken (Feedback 25.11.2026).
  $("hinaus-unter").replaceChildren(...(z.uebernommen
    ? [el("span", "unter-lang", s.hinausFolgt), el("span", "unter-kurz", s.hinausFolgtKurz),
       el("span", "unter-knapp", s.hinausFolgtKnapp)]
    : []));
  const ziel = $("hinaus");
  ziel.replaceChildren();
  const anhang = uebernommenerText();
  if (!z.prompt && !anhang) {
    ziel.classList.add("istleer");
    ziel.append(document.createTextNode(s.hinausLeer));
    return;
  }
  ziel.classList.remove("istleer");
  if (z.prompt) ziel.append(document.createTextNode(z.prompt));
  if (anhang) {
    ziel.append(el("span", "trenner", "———— " + s.trenner + " ————"));
    const teil = el("span", "anhang");
    maskiertSetzen(teil, anhang, (z.antwort && z.antwort.spans) || []);
    ziel.append(teil);
  }
  // Keine Zeichenzahl mehr hinter dem Titel (Feedback 21.10.2026: sie
  // irritierte nur).
}

/* Was NICHT zurueckgewandelt werden konnte, ist der wichtigste Teil der
 * Antwort. Sprachmodelle schreiben Platzhalter um — aus `[FULLNAME_1]` wird
 * `**[FULLNAME_1]**` oder `[Fullname_1]`. Der Server ersetzt das bewusst
 * nicht still, weil er sonst etwas einsetzte, das so nie vergeben wurde. Er
 * meldet es, und was er meldet, muss man SEHEN — sonst verschickt jemand
 * einen Brief, in dem `[FULLNAME_1]` steht.
 */
function zeichneOffen() {
  const s = t();
  const ziel = $("offen05");
  const gut = $("gut05");
  ziel.replaceChildren();
  gut.replaceChildren();
  if (!z.final) return;

  const fehlend = z.final.nicht_gefunden || [];
  // Geschlossen gilt fuer DIESEN Befund: `z.offenZu` haelt das Ergebnis, zu
  // dem das Kreuz geklickt wurde. Ein neues «Vokabular einpflegen» bringt
  // ein neues Ergebnis und damit den Banner wieder (Entscheid 18.10.2026).
  if (fehlend.length && z.offenZu !== z.final) {
    const kasten = el("div", "offen mit-kreuz");
    const zu = el("button", "offen-zu kreuz");
    zu.type = "button";
    zu.title = s.schliessen;
    zu.setAttribute("aria-label", s.schliessen);
    zu.append(zeichenSinnbild("schliessen", KNOPFBILDER));
    zu.addEventListener("click", () => { z.offenZu = z.final; zeichneOffen(); });
    kasten.append(zu);
    kasten.append(el("strong", null,
      s.offenText.replace("{}", String(fehlend.length))));
    const liste = el("div", "liste");
    for (const ph of fehlend) liste.append(el("span", null, ph));
    kasten.append(liste);
    // Die Hinweise des Servers nennen den wahrscheinlichen Grund —
    // meist eine abweichende Schreibweise.
    for (const h of (z.final.hinweise || [])) {
      kasten.append(el("p", "hinweis", hinweisText(h)));
    }
    ziel.append(kasten);
  } else if (z.final.ersetzt) {
    gut.textContent = s.gutText.replace("{}", String(z.final.ersetzt));
  }
}

/* Was in Bereich 05 WIRKLICH steht. Das ist ein Textfeld, und der Anwender
 * darf darin tippen — gefragt ist also der Feldinhalt und nicht die Fassung,
 * die der Server geschickt hat.
 */
function finalText() {
  const f = $("final");
  return f && !f.hidden ? f.value : (z.final && z.final.text) || "";
}

function zeichneFinal() {
  zeichneOffen();
  zeichneEinpflegenZeile();
  const hat = !!(z.final && z.final.text);
  $("leer-05").hidden = hat;
  $("final").hidden = !hat;
  const s = t();
  if (hat) {
    // NUR schreiben, wenn sich das Ergebnis wirklich geaendert hat. Bereich 05
    // ist ein Textfeld, und `zeichne` laeuft bei jeder Kleinigkeit; ein
    // bedingungsloses Setzen ueberschriebe die Bearbeitung des Anwenders und
    // wuerfe die Einfuegemarke ans Ende.
    //
    // Verglichen wird mit dem, was ZULETZT GESCHRIEBEN wurde — nicht mit dem,
    // was im Feld steht. Sonst kaeme ein zweites Einpflegen nie an, und
    // Bereich 05 zeigte weiter das alte Ergebnis. Ein veralteter fertiger Text,
    // der aussieht wie der neue, ist schlimmer als ein Knopf, der sichtbar
    // nichts tut — man kopiert ihn und merkt es nicht.
    if (z.final.text !== z.finalBearbeitet) {
      $("final").value = z.final.text;
      z.finalBearbeitet = z.final.text;
    }
    $("zahl-05").textContent = s.zeichenN($("final").value.length);
  } else {
    $("final").value = "";
    z.finalBearbeitet = null;
    $("zahl-05").textContent = s.zeichenN(0);
  }
  // Der Papierkorb gehoert hierher, hinter die Zuweisung — nicht nach
  // `zeichne()`. Dort laese er den ALTEN Feldinhalt, und der Knopf kaeme erst
  // beim naechsten Zeichnen. Die Anzeige darf nicht aus dem DOM lesen, was
  // derselbe Durchgang erst schreibt.
  $("knopf-leeren-final").disabled = !hat;
}
