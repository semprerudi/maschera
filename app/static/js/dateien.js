/* MASCHERA — Dateien hinein und zurueck (seit 3.5.0): Bilder, die nur der
 * Browser kennt, mehrere Dateien auf einmal und die bearbeitete Datei mit den
 * echten Werten.
 */

"use strict";

import { $, entsperre, fehlerText, hinweisSchluessel, holeDokument, holeRueckweg,
        leseHinweiseZeigen, liesDatei, meldungsZeile, passwortFrage, restStellen, t,
        z } from "./grund.js";
import { protokoll } from "./meldung.js";
import { zeichne } from "./ansicht.js";
import { abbruchSatz, fortschrittHolen, istAbbruch, laufAus, warteAuf,
        warteMeldet } from "./warten.js";
import { ablegen } from "./lauf.js";
import { hatWoerterbuch } from "./leeren.js";
import { blobSichern, meldeKopf, zeitstempel } from "./vokabular.js";

/* WebP, AVIF und auf dem Mac HEIC kennt der Browser, der Leser nicht: hier wird
 * daraus ein PNG, auf dem Geraet (seit 3.5.0). Was auch der Browser nicht
 * kennt, geht unveraendert weiter und bekommt die Absage mit dem Ausweg. */
async function alsLesbaresBild(datei) {
  if (!/\.(webp|avif|heic|heif)$/i.test(datei.name || "") || typeof createImageBitmap !== "function") return datei;
  try {
    const bild = await createImageBitmap(datei);
    const flaeche = document.createElement("canvas");
    flaeche.width = bild.width;
    flaeche.height = bild.height;
    const stift = flaeche.getContext("2d");
    stift.fillStyle = "#fff";
    stift.fillRect(0, 0, bild.width, bild.height);
    stift.drawImage(bild, 0, 0);
    bild.close();
    const png = await new Promise((fertig) => flaeche.toBlob(fertig, "image/png"));
    return png ? new File([png], datei.name.replace(/\.[^.]+$/, ".png"), { type: "image/png" }) : datei;
  } catch (e) {
    return datei;
  }
}

/* Mehrere Dateien auf einmal werden EIN Text: so hat dieselbe Person ueberall
 * denselben Platzhalter. Maskiert zurueck kommt jede im eigenen Format
 * (`dateienHerunter`). Bis 3.1.0 galt wortlos nur die erste. Die Namen der
 * Dateien stehen nicht im Text, sie tragen oft selbst einen Namen. */
const DATEIEN_HOECHSTENS = 30;
async function ablegenAlle(dateien) {
  const liste = [...(dateien || [])];
  if (liste.length < 2) return liste.length ? ablegen(liste[0]) : undefined;
  if (z.laeuft) return;
  $("fehler").replaceChildren();
  if (liste.length > DATEIEN_HOECHSTENS) {
    $("fehler").append(meldungsZeile("fehler-text",
      () => t().dateienZuviel.replace("{}", String(DATEIEN_HOECHSTENS))));
    return;
  }
  z.laeuft = true;
  zeichne();
  let signal = warteAuf("b01", t().lLesen, "lesen");
  fortschrittHolen();
  // Ein PDF mit Passwort mitten im Stapel: fragen und weiterlesen. Ohne Eingabe
  // fehlt nur diese Datei, mit ihrer Meldung.
  const liesOffen = async (datei) => {
    let gesperrt = null;
    for (let offen = datei; ;) {
      try {
        if (gesperrt) offen = await entsperre(datei, gesperrt.passwort, signal);
        return [offen, await liesDatei(offen, signal, true)];
      } catch (e) {
        if (!/^pdf_passwort/.test(e.schluessel || "")) throw e;
        laufAus();
        const frage = e.schluessel === "pdf_passwort" ? t().passwortFrage : t().passwortFalsch;
        const passwort = await passwortFrage(String(datei.name || "") + "\n" + frage);
        signal = warteAuf("b01", t().lLesen, "lesen");
        fortschrittHolen();
        if (passwort == null) throw e;
        gesperrt = { passwort };
      }
    }
  };
  const teile = [], gelesen = [], hinweise = [], absagen = [];
  try {
    for (const [i, datei] of liste.entries()) {
      $("warten-text").textContent = t().dateiVon.replace("{n}", String(i + 1)).replace("{von}", String(liste.length));
      try {
        const [lesbar, d] = await liesOffen(await alsLesbaresBild(datei));
        gelesen.push(lesbar);
        teile.push("=== " + t().dateiKopf.replace("{}", String(teile.length + 1)) + " ===\n\n" + (d.original || "").trim());
        for (const h of d.hinweise || []) {
          if (!hinweise.some((a) => hinweisSchluessel(a) === hinweisSchluessel(h))) hinweise.push(h);
        }
      } catch (e) {
        if (istAbbruch(e)) throw e;
        absagen.push([String(datei.name || ""), e]);
      }
    }
    if (teile.length) {
      z.orig = teile.join("\n\n") + "\n";
      $("orig").value = z.orig;
      z.datei = null;
      z.dateien = gelesen;
      z.dateiText = z.orig;
      z.antwort = null;
      z.bearbeiten = false;
      z.vokMeldung = null;
      const n = teile.length;
      $("fehler").append(meldungsZeile("hinweis", () => t().dateienGelesen.replace("{}", String(n)), "info"));
      leseHinweiseZeigen(hinweise);
    }
    for (const [name, e] of absagen) {
      $("fehler").append(meldungsZeile("fehler-text", () => name + ": " + fehlerText(e)));
    }
  } catch (e) {
    $("fehler").append(meldungsZeile("hinweis", istAbbruch(e) ? abbruchSatz() : () => fehlerText(e)));
  } finally {
    z.laeuft = false;
    laufAus();
    zeichne();
  }
}

/* EIN ZIP AUS FERTIGEN DATEIEN, ungepackt: Word und PDF sind schon gepackt.
 * Gebaut im Browser, so gehen die Dateien nicht noch einmal ueber den Server. */
const CRC = Array.from({ length: 256 }, (_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1;
  return c >>> 0;
});

function zipBauen(eintraege) {
  const d = new Date();
  const zeit = d.getHours() << 11 | d.getMinutes() << 5 | d.getSeconds() >> 1;
  const tag = (d.getFullYear() - 1980) << 9 | (d.getMonth() + 1) << 5 | d.getDate();
  const teile = [], verzeichnis = [];
  let ort = 0, laenge = 0;
  for (const { name, daten } of eintraege) {
    const n = new TextEncoder().encode(name);
    let crc = 0xFFFFFFFF;
    for (let i = 0; i < daten.length; i++) crc = CRC[(crc ^ daten[i]) & 255] ^ (crc >>> 8);
    // Ab «Fassung zum Lesen» gleich in beiden Koepfen; Bit 11: Namen in UTF-8.
    const kern = new DataView(new ArrayBuffer(26));
    [20, 0x0800, 0, zeit, tag].forEach((w, i) => kern.setUint16(i * 2, w, true));
    kern.setUint32(10, (crc ^ 0xFFFFFFFF) >>> 0, true);
    kern.setUint32(14, daten.length, true);
    kern.setUint32(18, daten.length, true);
    kern.setUint16(22, n.length, true);
    teile.push(Uint8Array.of(80, 75, 3, 4), kern.buffer, n, daten);
    const ende = new DataView(new ArrayBuffer(14));
    ende.setUint32(10, ort, true);
    verzeichnis.push(Uint8Array.of(80, 75, 1, 2, 20, 0), kern.buffer, ende.buffer, n);
    ort += 30 + n.length + daten.length;
    laenge += 46 + n.length;
  }
  const schluss = new DataView(new ArrayBuffer(22));
  schluss.setUint32(0, 0x06054B50, true);
  schluss.setUint16(8, eintraege.length, true);
  schluss.setUint16(10, eintraege.length, true);
  schluss.setUint32(12, laenge, true);
  schluss.setUint32(16, ort, true);
  return new Blob([...teile, ...verzeichnis, schluss.buffer], { type: "application/zip" });
}

/* Zwei Dateien gleichen Namens (aus zwei Ordnern) behalten beide ihren Platz. */
function eigenerName(name, belegt) {
  const [, stamm, endung] = /^(.*?)(\.[^.]*)?$/s.exec(name);
  let neu = name;
  for (let n = 2; belegt.has(neu.toLowerCase()); n++) neu = `${stamm} (${n})${endung || ""}`;
  belegt.add(neu.toLowerCase());
  return neu;
}

/* Mehrere Dateien nacheinander durch `holen`, das Ergebnis als ein ZIP. Was
 * nicht geht, steht mit Namen und Grund in der Liste; die anderen kommen. */
async function alsZip(dateien, kachel, name, holen) {
  if (z.laeuft) return;
  $("fehler").replaceChildren();
  z.laeuft = true;
  zeichne();
  const signal = warteAuf(kachel, t().erzDatei, "dokument");
  fortschrittHolen();
  const fertig = [], absagen = [], reste = [], belegt = new Set();
  let abbruch = false;
  try {
    for (const [i, datei] of dateien.entries()) {
      $("warten-text").textContent = t().dateiErz.replace("{n}", String(i + 1)).replace("{von}", String(dateien.length));
      try {
        const a = await holen(datei, signal);
        const eigen = eigenerName(a.name || datei.name, belegt);
        fertig.push({ name: eigen, daten: new Uint8Array(await a.blob.arrayBuffer()) });
        if (a.offen) reste.push(() => datei.name + ": " + a.offen());
      } catch (e) {
        if (istAbbruch(e)) throw e;
        absagen.push(() => datei.name + ": " + fehlerText(e));
      }
    }
    if (fertig.length) blobSichern(zipBauen(fertig), name + "-" + zeitstempel() + ".zip");
  } catch (e) {
    abbruch = true;
    $("fehler").append(meldungsZeile("hinweis", istAbbruch(e) ? abbruchSatz() : () => fehlerText(e)));
  } finally {
    z.laeuft = false;
    laufAus();
    zeichne();
  }
  return { abbruch: abbruch, fertig: fertig.length, von: dateien.length, absagen: absagen, reste: reste };
}

/* Was in der Liste steht: zuerst die fehlenden Dateien, dann die Reste. */
function zipMeldet(stand, restSatz) {
  if (stand.abbruch || !(stand.absagen.length || stand.reste.length)) return;
  const fehlt = () => t().zipTeilweise.replace("{n}", String(stand.fertig)).replace("{von}", String(stand.von));
  warteMeldet(() => [stand.absagen.length ? fehlt() : "", stand.reste.length ? restSatz() : ""].filter(Boolean).join(" "),
    () => [...stand.absagen, ...stand.reste].map((f) => f()).join("\n"));
}

/* Alle abgelegten Dateien maskiert, jede im eigenen Format, mit demselben
 * Woerterbuch: dieselbe Person heisst in jeder gleich. */
async function dateienHerunter() {
  const stand = await alsZip(z.dateien, "b02", "maschera-maskiert", async (datei, signal) => {
    const a = await holeDokument(datei, z.antwort.woerterbuch, z.dokumentTags, signal);
    return { ...a, offen: a.rest.length ? () => restStellen(a.rest).replace(/\n/g, "; ") : null };
  });
  if (!stand) return;
  protokoll("dokument", { ok: stand.fertig === stand.von, dateien: stand.fertig, rest: stand.reste.length });
  zipMeldet(stand, () => t().dokumentRest);
}

async function dateienZurueck(dateien) {
  if (dateien.length > DATEIEN_HOECHSTENS) {
    warteMeldet(() => t().dateienZuviel.replace("{}", String(DATEIEN_HOECHSTENS)));
    return;
  }
  let ersetzt = 0;
  const stand = await alsZip(dateien, "b04", "maschera-unmasked", async (datei, signal) => {
    const a = await holeRueckweg(datei, z.antwort.woerterbuch, signal);
    ersetzt += a.ersetzt;
    return { ...a, offen: a.fehlend.length ? () => a.fehlend.join(", ") : null };
  });
  if (!stand) return;
  protokoll("rueckweg", { ok: stand.fertig === stand.von, dateien: stand.fertig, ersetzt: ersetzt });
  if (stand.fertig) meldeKopf("meldung-04", t().rueckwegFertig.replace("{}", String(ersetzt)));
  zipMeldet(stand, () => t().rueckwegFehlend);
}

/* Der Gegenweg (seit 3.5.0): die Datei, die das KI-Werkzeug bearbeitet hat,
 * mit den echten Werten zurueck. Der Text in 04 und 05 bleibt unberuehrt. */
async function dateiZurueck(auswahl) {
  const dateien = [].concat(auswahl || []), datei = dateien[0];
  if (!datei || z.laeuft || !hatWoerterbuch()) return;
  if (dateien.length > 1) { await dateienZurueck(dateien); return; }
  $("fehler").replaceChildren();
  let melde = null;
  let stellen = null;
  z.laeuft = true;
  zeichne();
  const signal = warteAuf("b04", t().erzKlartext, "dokument");
  fortschrittHolen();
  try {
    const antwort = await holeRueckweg(datei, z.antwort.woerterbuch, signal);
    blobSichern(antwort.blob, antwort.name || datei.name);
    protokoll("rueckweg", { ok: true, ersetzt: antwort.ersetzt, fehlend: antwort.fehlend.length });
    meldeKopf("meldung-04", t().rueckwegFertig.replace("{}", String(antwort.ersetzt)));
    if (antwort.fehlend.length) {
      melde = () => t().rueckwegFehlend;
      stellen = () => antwort.fehlend.join("\n");
    }
  } catch (e) {
    if (istAbbruch(e)) {
      $("fehler").append(meldungsZeile("hinweis", abbruchSatz()));
    } else {
      $("fehler").append(meldungsZeile("fehler-text", () => fehlerText(e)));
      melde = () => fehlerText(e);
    }
  } finally {
    z.laeuft = false;
    laufAus();
    zeichne();
  }
  if (melde) warteMeldet(melde, stellen);
}

export { ablegenAlle, alsLesbaresBild, dateiZurueck, dateienHerunter, eigenerName, zipBauen };
