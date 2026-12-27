/* MASCHERA, Oberflaeche: Ein Lauf vom Dokument bis zur maskierten Datei.
 *
 * Ablegen, maskieren, herunterladen; welche Endung was kann.
 */

"use strict";

import { $, entsperre, fehlerText, hinweisSchluessel, holeDokument, leseHinweiseZeigen, liesDatei,
        maskiere, maskiereWord, meldungsZeile, passwortFrage, restStellen, t, z } from "./grund.js";
import { protokoll } from "./meldung.js";
import { reiterWaehlen, zeichne } from "./ansicht.js";
import { abbruchSatz, fortschrittHolen, istAbbruch, laufAnzeigen, laufAus, warteAuf,
        warteMeldet } from "./warten.js";
import { abgleichOrig, handlungSprung } from "./verbinde.js";
import { ANLEITUNG_VERZUG } from "./grosskachel.js";
import { blobSichern, zeitstempel } from "./vokabular.js";
import { alsLesbaresBild, dateienHerunter } from "./dateien.js";
import { anleitungZeigen, markeGesetzt } from "./start.js";

async function laufen() {
  // Maskiert, was in Spalte 1 steht — und NUR das. Eine Datei kommt ueber
  // `ablegen` dort hinein, nie direkt hierher.
  if (z.laeuft) return;
  abgleichOrig();
  z.laeuft = true;
  // Nach dem Maskieren zuerst der Text (Reiter, untereinander).
  if (z.reiter !== "text") reiterWaehlen("text");
  // Jeder neue Lauf nimmt die Uebernahme zurueck. Sonst stuende in der
  // dritten Spalte der Text von VORHIN, waehrend links schon ein anderes
  // Dokument liegt — und was dort steht, ist genau das, was hinausgeht.
  z.uebernommen = false;
  zeichne();
  $("fehler").replaceChildren();
  const signal = warteAuf("b02", t().wartenMaskieren, "maskieren");
  laufAnzeigen(null);
  // Schon jetzt springen, nicht erst am Ende. Der Balken steht ueber dem
  // Textfeld von 02; wer untereinander arbeitet, saehe ihn sonst gar nicht.
  // So steht der Kasten still da, und der Balken laeuft sichtbar darin.
  // Untereinander ganz nach unten: die Karte endet mit
  // «In Prompt übernehmen» und «Neu», und beides gehoert ins Bild.
  handlungSprung("b02", true);
  fortschrittHolen();
  try {
    const direkt = dokumentDirekt();
    z.antwort = wordDirekt() ? await maskiereWord(z.datei, signal)
                             : await maskiere(z.orig, signal);
    // Der Server fasst Leerzeilen zusammen (seit 2.7.0, `core/textform.py`).
    // 01 zeigt danach denselben Text, auf den sich das Ergebnis bezieht.
    if (z.antwort && typeof z.antwort.original === "string"
        && z.antwort.original !== z.orig) {
      z.orig = z.antwort.original;
      $("orig").value = z.orig;
      // Der Text ist noch der aus der Datei, nur bereinigt: ohne diese Zeile
      // hielt `dokumentDirekt()` ihn fuer bearbeitet, und der Knopf fuer das
      // maskierte Dokument verschwand.
      if (direkt) z.dateiText = z.orig;
    }
    z.bearbeiten = false;
    z.vokMeldung = null;
    // Beim ersten Ergebnis die Bedienung erklaeren (seit 25.11.2026).
    if (!markeGesetzt("anleitung")) z.anleitungFaellig = true;
  } catch (e) {
    z.antwort = null;
    z.bearbeiten = false;
    if (istAbbruch(e)) {
      $("fehler").append(meldungsZeile("hinweis", abbruchSatz()));
      return;
    }
    $("fehler").append(meldungsZeile("fehler-text", () => fehlerText(e)));
    // Die uebrigen Hinweise darunter — etwa der Balken «ohne Modell», der
    // beim leeren Befund doppelt zaehlt.
    // Ein Hinweis, der die Fehlerzeile wiederholt, gehoert nicht ein zweites
    // Mal darunter. Verglichen wird der SCHLUESSEL, nicht der Satz — so trifft
    // es auch nach einem Sprachwechsel zu. Der Textvergleich bleibt als zweiter
    // Weg: ein Server ohne Schluessel schickt nur Saetze.
    leseHinweiseZeigen(e.hinweise, (h) =>
      (e.schluessel && hinweisSchluessel(h) === e.schluessel)
      || (h && h.text) === e.message || h === e.message
      || (z.zustand && z.zustand.ohne_modell && hinweisSchluessel(h) === "ohne_modell"));
  } finally {
    z.laeuft = false;
    laufAus();
    zeichne();
    // Eine Sekunde spaeter, nicht sofort: sonst legte
    // sich der Dialog genau ueber den frisch maskierten Text, und man sah
    // nicht, was gerade passiert war. Laeuft inzwischen ein neuer Lauf oder
    // ist ein anderer Dialog offen, wartet er auf das naechste Maskieren.
    if (z.anleitungFaellig && z.antwort) {
      setTimeout(() => {
        if (!z.anleitungFaellig || z.laeuft || !z.antwort) return;
        if (["willkommen", "einst", "frage"].some((k) => $(k) && !$(k).hidden)) return;
        z.anleitungFaellig = false;
        anleitungZeigen(0);
      }, ANLEITUNG_VERZUG);
    }
    // Eine Meldung steht in 01: dorthin zurueck, sonst laege sie oben
    // ausserhalb des Bildes (seit dem Sprung ganz nach unten, 3.0.0).
    if (!z.antwort && $("fehler").childElementCount) handlungSprung("b01");
    // Sonst wird hier nicht gesprungen. Der Sprung VOR dem Lauf setzt den Kasten
    // bereits an seinen Platz. Wer den maskierten Text ansieht, korrigiert
    // darin — eine Bewegung in dem Augenblick naehme ihm die Stelle weg, an der
    // er gerade ist. Im Fehlerfall steht dort die Meldung, und weggerollt
    // laese sie niemand.
  }
}

/* Die maskierte Datei holen, mit Tags oder geschwaerzt, wie gemerkt. Im
 * Ladedialog: ein mehrseitiges PDF braucht
 * Sekunden, ein gescanntes Minuten; der Server meldet die Seiten.
 */
async function dokumentHerunter() {
  if (!z.antwort || !dokumentDirekt() || z.laeuft) return;
  if (z.dateien.length) { await dateienHerunter(); return; }
  $("fehler").replaceChildren();
  let melde = null;
  let stellen = null;
  const endung = dateiIstPdf() ? ".pdf" : dateiIstBild() ? bildEndung()
    : dateiIstBuero() ? "." + bueroEndung() : dateiIstText() ? "." + textEndung()
    : /\.dotx$/i.test(z.datei.name || "") ? ".dotx" : ".docx";
  z.laeuft = true;
  zeichne();
  const signal = warteAuf("b02", endung === ".pdf" ? t().erzPdf
    : /^\.do[ct]x$/.test(endung) ? t().erzWord : dateiIstBuero() || dateiIstText() ? t().erzDatei : t().erzBild,
  "dokument");
  fortschrittHolen();
  try {
    const antwort = await holeDokument(z.datei, z.antwort.woerterbuch, z.dokumentTags,
                                       signal);
    blobSichern(antwort.blob, antwort.name || "maschera-maskiert-" + zeitstempel() + endung);
    protokoll("dokument", { ok: true, rest: antwort.rest.length });
    // Die Datei ist da, aber nicht alles ist ersetzt: sagen, was und wo.
    if (antwort.rest.length) {
      melde = () => t().dokumentRest;
      stellen = () => restStellen(antwort.rest);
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

/* Gibt es das maskierte Dokument im Format der abgelegten Datei? Nur,
 * solange 01 genau den Text zeigt, den sie beim Einlesen ergab. Word wird
 * dafuer schon beim Maskieren ueber die Datei gelesen (Kopfzeilen,
 * Kommentare …), PDF ueber den Text wie jede andere Datei. */
function dokumentDirekt() {
  return (!!z.datei || z.dateien.length > 0) && z.orig === z.dateiText;
}

function dateiIstPdf() {
  return !!z.datei && /\.pdf$/i.test(z.datei.name || "");
}

// Bilder (seit 3.0.0): gelesen mit Texterkennung, geschwaerzt zurueck. PNG
// und JPEG behalten ihr Format, die anderen kommen als PNG (`bild.py`).
const BILDENDUNG = /\.(png|jpe?g|bmp|tiff?|gif)$/i;
function dateiIstBild() {
  return !!z.datei && BILDENDUNG.test(z.datei.name || "");
}
function bildEndung() {
  return /\.jpe?g$/i.test(z.datei.name || "") ? ".jpg" : ".png";
}

// PowerPoint, Excel, OpenDocument (seit 3.0.0): ueber das Woerterbuch
// maskiert (`buero_maske.py`).
const BUEROENDUNG = /\.(pptx|potx|xlsx|xlsm|xltx|xltm|odt|ods|odp|ott|ots|otp)$/i;

function dateiIstBuero() {
  return !!z.datei && BUEROENDUNG.test(z.datei.name || "");
}

function bueroEndung() {
  return (BUEROENDUNG.exec(z.datei.name || "") || ["", "pptx"])[1].toLowerCase();
}

// Textdateien (seit 3.5.0): HTML bleibt HTML, CSV bleibt CSV (`text_maske.py`).
// RTF, Mails und Kontakte haben kein eigenes Format zurueck, ihr Text steht
// schon unter «Herunterladen».
const TEXTENDUNG = /\.(html?|xml|json|csv|tsv|ya?ml|ini|sql|txt|text|md|log|tex|rst|adoc|srt|vtt)$/i;

function dateiIstText() {
  return !!z.datei && TEXTENDUNG.test(z.datei.name || "");
}

function textEndung() {
  return (TEXTENDUNG.exec(z.datei.name || "") || ["", "txt"])[1].toLowerCase();
}

/* Das Wort des Formats im Splitknopf: «Word», «PDF», «PowerPoint» … */
function dokumentFormat() {
  if (z.dateien.length) return t().dateienKnopf.replace("{}", String(z.dateien.length));
  if (dateiIstText()) return textEndung().toUpperCase();
  return dateiIstPdf() ? t().pdfKnopf : dateiIstBild() ? t().bildKnopf
    : dateiIstBuero() ? bueroKnopf() : t().wordKnopf;
}

function bueroKnopf() {
  const e = bueroEndung();
  // Vorlagen zaehlen zu ihrem Programm: .potx ist PowerPoint, nicht
  // OpenDocument.
  return e.startsWith("p") ? t().pptxKnopf : e.startsWith("x") ? t().xlsxKnopf : t().odfKnopf;
}

function wordDirekt() {
  return dokumentDirekt() && !!z.datei && /\.(docx|dotx)$/i.test(z.datei.name || "");
}

async function ablegen(datei, passwort) {
  // Ablegen liest EIN und maskiert NICHT. Maskieren ist die Handlung, um
  // die es hier geht; sie hat einen eigenen Knopf, weil sie eine Entscheidung
  // ist.
  if (z.laeuft) return;
  z.laeuft = true;
  zeichne();
  $("fehler").replaceChildren();
  // Derselbe Ladedialog wie beim Maskieren: eine grosse Datei braucht Sekunden, ein gescanntes PDF
  // Minuten. Der Server meldet die Seiten, der Balken zeigt sie.
  const signal = warteAuf("b01", t().lLesen, "lesen");
  fortschrittHolen();
  let gesperrt = null;
  try {
    if (passwort != null) datei = await entsperre(datei, passwort, signal);
    datei = await alsLesbaresBild(datei);
    const d = await liesDatei(datei, signal);
    z.orig = d.original || "";
    $("orig").value = z.orig;
    z.datei = /\.(docx|dotx|pdf)$/i.test(datei.name || "") || BILDENDUNG.test(datei.name || "")
      || BUEROENDUNG.test(datei.name || "") || TEXTENDUNG.test(datei.name || "")
      ? datei : null;
    z.dateien = [];
    z.dateiText = z.orig;
    // Was vorher da war, gehoert nicht zu diesem Text.
    z.antwort = null;
    z.bearbeiten = false;
    z.vokMeldung = null;
    // Hinweise des Lesers — mehrere Nachrichten in einer Mailbox, eine
    // ungewoehnliche Kodierung — gehoeren angezeigt, auch wenn das Lesen
    // geglueckt ist. Sie sind kein Fehler, aber sie aendern, was in
    // Spalte 1 steht.
    leseHinweiseZeigen(d.hinweise);
  } catch (e) {
    if (istAbbruch(e)) {
      $("fehler").append(meldungsZeile("hinweis", abbruchSatz()));
      return;
    }
    $("fehler").append(meldungsZeile("fehler-text", () => fehlerText(e)));
    if (/^pdf_passwort/.test(e.schluessel || "")) gesperrt = e.schluessel;
    // Dieselbe Doppelung wie beim Maskieren, siehe dort.
    leseHinweiseZeigen(e.hinweise, (h) =>
      (e.schluessel && hinweisSchluessel(h) === e.schluessel)
      || (h && h.text) === e.message || h === e.message);
  } finally {
    z.laeuft = false;
    laufAus();
    zeichne();
  }
  if (!gesperrt) return;
  // Erst wenn der Ladedialog weg ist: er laege ueber der Frage. «Abbrechen»
  // laesst die Meldung stehen, sie nennt den Ausweg.
  const eingetippt = await passwortFrage(gesperrt === "pdf_passwort" ? t().passwortFrage : t().passwortFalsch);
  if (eingetippt != null) await ablegen(datei, eingetippt);
}

export { ablegen, bueroEndung, dateiIstBild, dateiIstBuero, dateiIstPdf, dateiIstText,
        dokumentDirekt, dokumentFormat, dokumentHerunter, laufen };
