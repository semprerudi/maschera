/* MASCHERA, Oberflaeche: Horcher der Dialoge und der Einstellungen.
 */

"use strict";

import { $, DIENSTE, fehlerText, frageSchliessen, setzeRegeln, t, warnungText,
        z } from "./grund.js";
import { KNOPFBILDER, zeichenSinnbild } from "./sinnbilder.js";
import { adresseGeaendert, befundeLeeren, befundFuer, einstellungenAbbrechen, einstellungenOeffnen,
        einstellungenSchliessen, einstMomentaufnahme, feldMarkieren, gesendeteDienste,
        kannNeuStarten, merkeFenster, regelnSchalterZeigen, schluesselKopieren, schnittstelleSetzen,
        sichereEinstellungen, zeichneDienstliste, zeichnePruefknopf } from "./einstellungen.js";
import { hintergrundSchliesst, seiteSchliessen, zeichneDienstmenu } from "./menue.js";
import { zeichne } from "./ansicht.js";
import { anleitungAusrichten, anleitungBlaettern, anleitungSchliessen, anlSeiten, markeSetzen,
        willkommenBlaettern, willkommenNummern, willkommenSchliessen } from "./start.js";

/* Rueckfrage, Seite, Willkommen, Bedienung. */
function verbindeDialoge() {
  // --- Einstellungen ---
  $("knopf-einstellungen").addEventListener("click", einstellungenOeffnen);
  $("knopf-einst-zu").addEventListener("click", einstellungenSchliessen);
  $("knopf-einst-abbrechen").addEventListener("click", einstellungenAbbrechen);
  // Escape bricht ab — aber nicht, wenn die Rueckfrage darueber offen ist:
  // deren eigener Horcher nimmt das Escape (und ruft `preventDefault`).
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || e.defaultPrevented) return;
    if ($("einst").hidden || !$("frage").hidden) return;
    einstellungenAbbrechen();
  });
  $("frage-ja").addEventListener("click", () => frageSchliessen(true));
  $("frage-nein").addEventListener("click", () => frageSchliessen(false));
  // Ein Klick neben den Kasten ist ein Nein — nie ein Ja.
  hintergrundSchliesst($("frage"), () => frageSchliessen(false));
  $("frage").addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.preventDefault(); frageSchliessen(false); }
    else if (e.key === "Enter" && e.target === $("frage-eingabe")) {
      e.preventDefault(); frageSchliessen(true);
    }
  });
  $("knopf-seite-zu").addEventListener("click", seiteSchliessen);
  // Der Klick auf den Hintergrund schliesst ebenfalls. Nur der Hintergrund
  // selbst, nicht ein Kind — sonst schloesse jeder Klick im Text die Seite.
  hintergrundSchliesst($("seite"), seiteSchliessen);
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || e.defaultPrevented) return;
    if ($("seite").hidden || !$("frage").hidden) return;
    e.preventDefault();
    seiteSchliessen();
  });

  // Der Willkommensschirm: Kreuz, Escape und der Hintergrund schliessen,
  // die Pfeiltasten blaettern, das Kreuzchen merkt sich sofort.
  const willkommenZu = $("knopf-willkommen-zu");
  willkommenZu.append(zeichenSinnbild("schliessen", KNOPFBILDER));
  willkommenZu.addEventListener("click", () => willkommenSchliessen(false));
  hintergrundSchliesst($("willkommen"), () => willkommenSchliessen(false));
  $("knopf-willkommen-zurueck").addEventListener("click",
    () => willkommenBlaettern(-1));
  $("knopf-willkommen-weiter").addEventListener("click", () => {
    if (z.willkommenSeite >= willkommenNummern().length - 1) {
      willkommenSchliessen(false);
    } else {
      willkommenBlaettern(1);
    }
  });
  $("willkommen-nie").addEventListener("change",
    (e) => markeSetzen("willkommen", e.target.checked));
  const anleitungZu = $("knopf-anleitung-zu");
  anleitungZu.append(zeichenSinnbild("schliessen", KNOPFBILDER));
  anleitungZu.addEventListener("click", anleitungSchliessen);
  hintergrundSchliesst($("anleitung"), anleitungSchliessen);
  $("knopf-anleitung-zurueck").addEventListener("click",
    () => anleitungBlaettern(-1));
  $("knopf-anleitung-weiter").addEventListener("click", () => {
    if (z.anleitungSeite >= anlSeiten().length - 1) anleitungSchliessen();
    else anleitungBlaettern(1);
  });
  window.addEventListener("resize", () => {
    if (!$("anleitung").hidden) anleitungAusrichten();
  });
  $("anleitung-nie").addEventListener("change",
    (e) => markeSetzen("anleitung", e.target.checked));
  $("anleitung").addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.preventDefault(); anleitungSchliessen(); }
    else if (e.key === "ArrowRight") { e.preventDefault(); anleitungBlaettern(1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); anleitungBlaettern(-1); }
  });
  $("willkommen").addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.preventDefault(); willkommenSchliessen(false); }
    else if (e.key === "ArrowRight") { e.preventDefault(); willkommenBlaettern(1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); willkommenBlaettern(-1); }
  });
  // Seit 17.10.2026 ein ABBRECHEN, kein Speichern (Issue #11) — wie bei der
  // Rueckfrage: ein Klick neben den Kasten ist ein Nein, nie ein Ja.
  hintergrundSchliesst($("einst"), einstellungenAbbrechen);
}

/* Die Knoepfe im Dialog Einstellungen. */
function verbindeEinstellungen() {
  // Die Portpruefung fragt wirklich nach und liest `dienst`. Wer auf 4141
  // antwortet, ist noch lange nicht MASCHERA.
  for (const feld of ["einst-adresse", "einst-port"]) {
    $(feld).addEventListener("input", () => zeichnePruefknopf());
  }
  $("knopf-pruefen").addEventListener("click", async () => {
    const befund = $("einst-befund");
    // Neue Adresse: speichern und — im eigenen Fenster — neu starten. Im
    // Browser kann sich die Seite nicht selbst neu starten; dann sagt sie,
    // ab wann es gilt.
    if (adresseGeaendert()) {
      befundeLeeren();
      try {
        await sichereEinstellungen();
      } catch (e) {
        const wo = befundFuer(e);
        feldMarkieren(e, gesendeteDienste());
        wo.className = "einst-befund schlecht";
        wo.textContent = fehlerText(e);
        zeichneDienstliste();
        wo.scrollIntoView({ block: "center" });
        return;
      }
      // Jetzt gespeichert: ein spaeteres Abbrechen nimmt das nicht zurueck.
      z.einstVorher = einstMomentaufnahme();
      if (kannNeuStarten()) {
        befund.className = "einst-befund";
        befund.textContent = t().startetNeu;
        await window.pywebview.api.neustart();
      } else {
        befund.className = "einst-befund gut";
        befund.textContent = t().giltNachNeustart;
      }
      return;
    }
    const adr = $("einst-adresse").value.trim() || "127.0.0.1";
    // Kein Rueckfall auf eine Zahl. Ist das Feld leer, gibt es nichts zu
    // pruefen, und das gehoert gesagt statt geraten: eine Pruefung gegen einen
    // erratenen Port meldete etwas ueber einen anderen Dienst, als der Anwender
    // vor sich sieht.
    const port = $("einst-port").value.trim();
    if (!port) {
      befund.className = "einst-befund schlecht";
      befund.textContent = t().portFehlt;
      return;
    }
    befund.className = "einst-befund";
    befund.textContent = t().pruefeLaeuft;
    try {
      /* nach-aussen-erlaubt: Portpruefung
       * Die EINZIGE Stelle, die eine fremde Adresse anspricht — und sie muss es,
       * sonst prueft sie nichts. Was hinausgeht, ist ein GET auf `/api/zustand`
       * an eine Adresse, die der Anwender selbst getippt hat. Kein
       * Dokumentinhalt, kein Woerterbuch, kein Platzhalter. `tests/test_app.py`
       * zaehlt die so markierten Stellen und schlaegt an, sobald es mehr als diese
       * eine wird.
       */
      // IPv6 (`::1`) in Klammern, sonst ist die Adresse ungueltig.
      const wirt = adr.includes(":") && !adr.startsWith("[") ? "[" + adr + "]" : adr;
      const a = await fetch("http://" + wirt + ":" + port + "/api/zustand");
      const d = await a.json();
      if (d.dienst !== "maschera") {
        befund.className = "einst-befund schlecht";
        befund.textContent = t().falscherDienst.replace("{}", String(d.dienst));
        return;
      }
      befund.className = "einst-befund gut";
      befund.textContent = t().dienstDa
        .replace("{v}", d.version || "?")
        .replace("{m}", d.modell || "—");
    } catch (e) {
      befund.className = "einst-befund schlecht";
      // Kommt die Anfrage nicht an, ist das die ganze Auskunft: dort horcht
      // niemand. «Keine Antwort: Keine Verbindung …» sagte dasselbe zweimal.
      befund.textContent = e instanceof TypeError
        ? t().keinDienstDa.replace("{}", adr + ":" + port)
        : t().keinDienst.replace("{}", fehlerText(e));
    }
  });

  // Vorgabedienste zurueckholen (seit 2.1, Feedback 21.10.2026): wer sie
  // beim Aufraeumen entfernt und gespeichert hat, hatte keinen Weg zurueck.
  // Fehlende werden angefuegt, eigene Dienste bleiben, nichts wird ersetzt.
  // Gespeichert wird erst mit «Speichern & schliessen», wie bei allem hier.
  $("knopf-dienste-vorgabe").addEventListener("click", () => {
    const da = new Set(z.dienste.map((d) => d.id));
    for (const d of DIENSTE) if (!da.has(d.id)) z.dienste.push({ ...d });
    zeichneDienstliste(); zeichneDienstmenu(); zeichne();
  });
  $("knopf-dienst-neu").addEventListener("click", () => {
    z.dienste.push({ id: "eigen" + Date.now(), name: "", url: "" });
    zeichneDienstliste();
    zeichne();
  });

  $("schalter-fenster").addEventListener("click", () => {
    z.eigenesFenster = !z.eigenesFenster;
    $("schalter-fenster").setAttribute("aria-checked",
                                       String(z.eigenesFenster));
  });

  // Diese beiden werden SOFORT gesichert. `app/fenster.py` liest sie beim
  // Start, nicht ueber die Oberflaeche — was hier nur in `z` stuende, waere
  // beim naechsten Oeffnen wieder fort.
  $("schalter-tray").addEventListener("click", () => {
    z.tray = !z.tray;
    $("schalter-tray").setAttribute("aria-checked", String(z.tray));
    merkeFenster();
  });
  // Sofort beim Dienst, nicht erst beim Speichern: der Schluessel entsteht
  // dort, und er soll sofort zum Kopieren dastehen.
  $("schalter-schnittstelle").addEventListener("click", () => {
    schnittstelleSetzen(!z.schnittstelleAn);
  });
  $("knopf-schluessel-neu").addEventListener("click", () => {
    schnittstelleSetzen(true);
  });
  $("knopf-schluessel-kopieren").addEventListener("click", schluesselKopieren);
  $("schalter-widget").addEventListener("click", () => {
    z.fenstermodus = z.fenstermodus === "widget" ? "voll" : "widget";
    $("schalter-widget").setAttribute("aria-checked",
                                      String(z.fenstermodus === "widget"));
    merkeFenster();
  });

  // Der Schalter speichert sofort, samt dem Text im Feld: «aus» soll nicht
  // erst mit einem zweiten Knopf gelten (seit 2.10.0).
  $("schalter-regeln").addEventListener("click", async () => {
    const befund = $("einst-regeln-befund");
    const neu = !z.regelnAn;
    try {
      const d = await setzeRegeln($("einst-regeln").value, neu);
      regelnSchalterZeigen(neu);
      befund.className = "einst-befund gut";
      befund.textContent = warnungText(d);
    } catch (e) {
      befund.className = "einst-befund schlecht";
      befund.textContent = fehlerText(e);
    }
  });
  $("knopf-regeln-speichern").addEventListener("click", async () => {
    const befund = $("einst-regeln-befund");
    try {
      const d = await setzeRegeln($("einst-regeln").value, true);
      befund.className = "einst-befund gut";
      befund.textContent = warnungText(d);
    } catch (e) {
      // ⚠️ Abgelehnte Regeln lassen die bestehende Datei unberuehrt — das
      // macht der Server. Hier zaehlt nur, dass der Grund sichtbar wird.
      befund.className = "einst-befund schlecht";
      befund.textContent = fehlerText(e);
    }
  });
}

export { verbindeDialoge, verbindeEinstellungen };
