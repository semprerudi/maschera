/* MASCHERA, Oberflaeche: die Sinnbilder der Menues und Knoepfe, als Strichzeichnung.
 *
 * Teil von `app/static/js/`; Begruendung in `grund.js`.
 */

"use strict";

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
  rueckgaengig: ["M9 14 4 9l5-5", "M4 9h10.5a5.5 5.5 0 0 1 0 11H11"],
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

export { KNOPFBILDER, MENUEBILDER, zeichenSinnbild };
