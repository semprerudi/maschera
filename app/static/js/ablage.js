/* MASCHERA, Oberflaeche: Dateien auf die Seite ziehen.
 */

"use strict";

import { $, meldungsZeile, t, z } from "./grund.js";
import { protokoll } from "./meldung.js";
import { ablageFernMass, ablageGrossAuf, ablageGrossZu, ablageOben,
        ZIEH_NETZ_MS } from "./menue.js";
import { zeichne } from "./ansicht.js";
import { handlungSprung } from "./verbinde.js";
import { allesLeeren, neuOk, verwerfenOk } from "./leeren.js";
import { ablegenAlle } from "./dateien.js";

/* Dateien auf die Seite ziehen. */
function verbindeAblage() {
  const ablage = $("ablage");
  ablage.addEventListener("dragover", (e) => {
    e.preventDefault(); ablage.classList.add("drueber");
  });
  ablage.addEventListener("dragleave", () => {
    ablage.classList.remove("drueber");
  });
  const ablageGross = $("ablage-gross");
  ablageGross.addEventListener("dragover", (e) => {
    e.preventDefault(); ablageGross.classList.add("drueber");
  });
  ablageGross.addEventListener("dragleave", () => {
    ablageGross.classList.remove("drueber");
  });
  ablage.addEventListener("drop", abgelegt);
  ablageGross.addEventListener("drop", abgelegt);
  async function abgelegt(e) {
    e.preventDefault(); ablage.classList.remove("drueber");
    ablageGross.classList.remove("drueber");
    schleierAus();
    const d = [...((e.dataTransfer && e.dataTransfer.files) || [])];
    if (d.length) {
      if (await verwerfenOk()) ablegenAlle(d);
      return;
    }
    // Apple Mail & Co. liefern ein Versprechen statt einer Datei. Kein
    // stilles Nichts: sagen, was zu tun ist, und welche Dateien gehen. Die
    // Typen der Quelle stehen seit 3.0.0 im Protokoll, nicht mehr in
    // der Meldung: fuer den Anwender sagten sie nichts.
    const typen = Array.prototype.slice.call(
      (e.dataTransfer && e.dataTransfer.types) || []).join(", ");
    protokoll("ablage_ohne_datei", { typen });
    $("fehler").replaceChildren(meldungsZeile("fehler-text", () => t().drop_ohne_datei));
  }

  // ZWEI Dinge auf der ganzen Seite, nicht nur auf der Flaeche.
  //
  // Erstens: wer eine Datei ueber das Fenster zieht, sieht, WOHIN sie gehoert
  // — die Seite dunkelt ab, die Ablageflaeche bleibt hell.
  //
  // Zweitens, und das ist kein Schmuck: ohne `preventDefault` auf dem
  // Dokument OEFFNET der Browser die abgelegte Datei und ersetzt damit die
  // Oberflaeche. Im eigenen Fenster gibt es dann keine Adresszeile, um
  // zurueckzukommen — und ein ungespeichertes Woerterbuch waere weg.
  //
  // Kein Zaehlen von dragenter/dragleave: beim Wechsel zwischen Kindelementen
  // feuert `dragleave` NACH dem `dragenter` des neuen Ziels, und der Schleier
  // flackert. Stattdessen haelt ein Zeitgeber ihn, solange `dragover`
  // nachkommt — waehrend des Ziehens etwa alle 100 ms.
  const traegtDatei = (e) => {
    const t = e.dataTransfer && e.dataTransfer.types;
    if (!t) return false;
    return Array.prototype.indexOf.call(t, "Files") !== -1;
  };
  function schleierAus() {
    clearTimeout(z.ziehUhr); z.ziehUhr = null;
    $("ziehschleier").hidden = true;
    document.body.classList.remove("zieht", "zieht-fern");
    ablageGrossZu();
    $("ablage-fern").hidden = true;
    $("ablage-fern").classList.remove("drueber");
  }
  // Steht 01 nicht im Bild, erscheint die Ablage in der Mitte des Fensters. Weiter unten abgelegt heisst: neu beginnen.
  function erstesImBild() {
    // Seit 3.0.0: gezaehlt wird, was von Zeile und Textfeld unter
    // Kopfzeile und Schrittleiste noch zu sehen ist. Weniger als 160 px,
    // und die ferne Ablage uebernimmt.
    const r = $("rumpf01").getBoundingClientRect();
    const oben = Math.max(ablageOben(), $("ablagezeile").getBoundingClientRect().top);
    return Math.min(r.bottom, window.innerHeight) - oben >= 160;
  }
  const fern = $("ablage-fern");
  fern.addEventListener("dragover", (e) => {
    e.preventDefault(); fern.classList.add("drueber");
  });
  fern.addEventListener("dragleave", () => fern.classList.remove("drueber"));
  // Eine Datei irgendwo ausserhalb der Flaeche von 01: EIN Ablauf mit
  // «Neu», samt derselben Rueckfrage, dann oben einlesen.
  async function neuMitDatei(d) {
    if (!(await neuOk())) return;
    allesLeeren();
    zeichne();
    handlungSprung("b01");
    ablegenAlle(d);
  }
  // ⚠️ SEIT 23.10.2026: das Ende sagen die Ereignisse, nicht eine kurze Uhr.
  // Bis dahin schloss alles nach 250 ms ohne `dragover`. Ruht die Maus,
  // feuern Browser `dragover` aber nur noch etwa alle 350 ms (±200), und
  // die grosse Ablage fiel unter einer still gehaltenen Datei zusammen. Jetzt schliessen `drop`, `dragend` und das
  // Verlassen des Fensters; die Uhr ist nur noch das Netz, wenn keines
  // davon kommt, und laeuft ueber der Ablage gar nicht.
  document.addEventListener("dragover", (e) => {
    if (!traegtDatei(e)) return;
    e.preventDefault();
    $("ziehschleier").hidden = false;
    document.body.classList.add("zieht");
    // Nur EINE Ablage: stand 01 halb unter der
    // Kopfzeile, wuchs die grosse dort und die ferne erschien zusaetzlich.
    // Ist 01 nicht im Bild, bleibt die grosse zu.
    fern.hidden = erstesImBild();
    document.body.classList.toggle("zieht-fern", !fern.hidden);
    if (fern.hidden) ablageGrossAuf(); else ablageGrossZu();
    if (!fern.hidden) {
      $("ablage-fern-text").textContent = t().dropFern;
      ablageFernMass(fern);
    }
    clearTimeout(z.ziehUhr);
    const ueberAblage = e.target && ($("ablage-gross").contains(e.target)
                                     || fern.contains(e.target));
    if (!ueberAblage) z.ziehUhr = setTimeout(schleierAus, ZIEH_NETZ_MS);
  });
  document.addEventListener("dragleave", (e) => {
    // Nur das Verlassen des FENSTERS: dann gibt es kein Ziel mehr, und die
    // Maus steht am oder ausserhalb des Randes. Ein Wechsel zwischen zwei
    // Elementen der Seite traegt ein Ziel und schliesst nichts.
    if (e.relatedTarget) return;
    const x = e.clientX, y = e.clientY;
    if (x <= 0 || y <= 0 || x >= window.innerWidth || y >= window.innerHeight) {
      schleierAus();
    }
  });
  document.addEventListener("dragend", schleierAus);
  document.addEventListener("drop", (e) => {
    // Nie den Browser die Datei oeffnen lassen. Auf der Flaeche von 01 hat
    // `abgelegt` schon gehandelt; ueberall sonst beginnt eine Datei neu
    // (seit 2.10.0).
    const ziel = e.target;
    if (ziel && ($("ablage").contains(ziel) || $("ablage-gross").contains(ziel))) return;
    e.preventDefault();
    schleierAus();
    const d = [...((e.dataTransfer && e.dataTransfer.files) || [])];
    if (d.length) neuMitDatei(d);
  });
}

export { verbindeAblage };
