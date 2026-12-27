/* MASCHERA, Oberflaeche: Vokabular sichern und einlesen.
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`.
 */

"use strict";

import { $, el, frage, passwortFrage, t, z } from "./grund.js";
import { KNOPFBILDER, zeichenSinnbild } from "./sinnbilder.js";
import { zeichne } from "./ansicht.js";
import { hatWoerterbuch, verwerfenOk } from "./verbinde.js";

/* ========================================================================
 * Vokabular sichern und einlesen
 *
 * **Keine Bequemlichkeit.** Nichts wird auf die Platte geschrieben — nach
 * dem Schliessen des Fensters ist das Woerterbuch weg, und ein maskierter
 * Text ohne Woerterbuch laesst sich NIE mehr zurueckwandeln.
 *
 * **Die Datei traegt alle Originalwerte**, mit einem Passwort verschluesselt
 * (seit 3.5.0, freiwillig), sonst im KLARTEXT. Sie ist die
 * Umkehrung dessen, was das Werkzeug tut. Deshalb fragt `vokabularSichern`
 * jedes Mal nach, und der Dateiname sagt, was darin liegt: ein Griff, der Personendaten
 * auf die Platte legt, soll nicht aussehen wie «Kopieren».
 *
 * **Nur eigene Vokabulare laden.** Ein fremdes Vokabular bestimmt, was bei
 * der Rueckwandlung eingesetzt wird — wer eines unterschiebt, kann einen
 * Namen oder Betrag im Ergebnis vertauschen.
 *
 * **Der Server ist nicht beteiligt.** Blob hinaus, FileReader herein. Es
 * gibt keinen Endpunkt dafuer und soll keinen geben.
 * ====================================================================
 */

const VOK_FASSUNG = 1;

/* Nicht `PH_RE` nehmen: die traegt `g`, und `g`-Ausdruecke merken sich
 * `lastIndex` ueber `.test`-Aufrufe hinweg — jeder zweite Schluessel waere
 * grundlos abgewiesen worden. Hier braucht es ohnehin die verankerte Form:
 * `[FULLNAME_1] ` mit Anhang ist kein gueltiger Schluessel.
 */
const VOK_PH_RE = /^\[[A-Za-z][A-Za-z0-9_]*_\d+[a-z]*\]$/;

function zeitstempel() {
  const d = new Date(), p = (n) => String(n).padStart(2, "0");
  return d.getFullYear() + p(d.getMonth() + 1) + p(d.getDate())
       + "-" + p(d.getHours()) + p(d.getMinutes());
}

function vokabularDatei() {
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  return {
    maschera: "vokabular",
    fassung: VOK_FASSUNG,
    erstellt: new Date().toISOString(),
    label_hash: (z.zustand && z.zustand.label_hash) || null,
    eintraege: Object.keys(wb).length,
    woerterbuch: wb,
    maskiert: (z.antwort && z.antwort.maskiert) || ""
  };
}

/* ⚠️ Maskierter und finaler Text gehen ohne Rueckfrage auf die Platte, das
 * Woerterbuch fragt vorher. Der maskierte Text traegt keine Personendaten
 * mehr; der finale (05) traegt sie wieder, er ist zurueckgewandelt — wie das
 * Original, das der Anwender selbst hereingegeben hat. Gefragt wird nur beim
 * Schluessel, sonst waere die Rueckfrage eine Gewohnheit statt einer
 * Warnung (Gegenpruefung 4.12.2026, G9: der Kommentar sagte, beide seien
 * ohne Personendaten). */
function blobSichern(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  // Der Blob liegt sonst bis zum Entladen im Speicher, hier mit
  // Personendaten drin, also so kurz wie moeglich.
  setTimeout(() => URL.revokeObjectURL(url), 0);
}

function textHerunter(text, name) {
  if (!text) return;
  const blob = new Blob([text], { type: "text/plain;charset=utf-8" });
  blobSichern(blob, name + "-" + zeitstempel() + ".txt");
}

/* Eine Meldung erscheint dort, wo der Anwender steht. Ist der
 * Einstellungsdialog offen, verdeckt er den Vokabularbereich von 05 — eine
 * Meldung nur dort machte aus einem erklaerten Fehlschlag («Einfuegen» im
 * Dialog) einen Knopf, der nichts tut. Ist er zu, gehoert die Meldung in
 * den Vokabularbereich und NICHT in den Dialog, auch nicht beim naechsten
 * Oeffnen. EINE Funktion entscheidet, zwei Kanaele tragen. */
/* Eine Meldung im Kopf DER Kachel, um die es geht (seit 2.1, Feedback
 * 21.10.2026: «Vorlage gespeichert» stand in 02). Einblenden, fuenf
 * Sekunden stehen lassen, ausblenden. Der volle Satz steht im Tooltip,
 * falls der Kopf ihn kuerzt. Ist der Einstellungsdialog offen, geht die
 * Meldung dorthin wie bei `meldeVok()`.
 */
const KOPFMELDUNG_MS = 5000;
const kopfmeldungUhr = {};
function meldeKopf(kennung, text) {
  if (!$("einst").hidden) { meldeVok(text); return; }
  const ziel = $(kennung);
  if (!ziel) return;
  ziel.textContent = text;
  ziel.title = text;
  ziel.classList.add("an");
  clearTimeout(kopfmeldungUhr[kennung]);
  kopfmeldungUhr[kennung] = setTimeout(() => {
    ziel.classList.remove("an");
    // Erst nach dem Ausblenden leeren, sonst springt der Kopf.
    setTimeout(() => { if (!ziel.classList.contains("an")) ziel.textContent = ""; }, 300);
  }, KOPFMELDUNG_MS);
}

function meldeVok(text) {
  if (!$("einst").hidden) z.einstMeldung = text;
  else z.vokMeldung = text;
  zeichne();
}

/* Ein Schritt zurueck nach dem Entfernen (Gemini G29): ein Fehlklick legte
 * sonst einen Namen frei. Nur solange seither nichts am Text geschah, sonst
 * ginge die neuere Aenderung verloren. */
function entferntesZurueck() {
  const e = z.entfernt;
  return e && e.antwort === z.antwort && e.stand === z.antwort.maskiert ? e : null;
}

function zeichneRueckgaengig(ziel) {
  const e = entferntesZurueck();
  if (!e) return;
  const zeile = el("p", "hinweis rueckgaengig");
  const knopf = el("button", "tat neben klein");
  knopf.type = "button";
  knopf.id = "knopf-rueckgaengig" + (ziel.id === "hinweise" ? "" : "-vok");
  knopf.append(zeichenSinnbild("rueckgaengig", KNOPFBILDER), el("span", null, t().rueckgaengig));
  knopf.addEventListener("click", () => {
    // Werte, die seither von Hand geaendert wurden, bleiben (Gemini N7).
    if (entferntesZurueck() === e) {
      Object.assign(z.antwort, e.vorher,
                    { woerterbuch: { ...e.vorher.woerterbuch, ...z.antwort.woerterbuch } });
    }
    z.entfernt = null;
    zeichne();
  });
  zeile.append(el("span", null, t().entferntHinweis.replace("{}", e.ph)), knopf);
  ziel.append(zeile);
}

/* Das Vokabular mit Passwort (seit 3.5.0). Gerechnet wird im Browser mit
 * dessen eigener Kryptografie: das Passwort und die Werte gehen nie an den
 * Server.
 *
 * AES-256-GCM, der Schluessel aus dem Passwort mit PBKDF2-SHA256 und 600 000
 * Runden (Empfehlung der OWASP), Salz und Nonce je Datei neu. GCM merkt jede
 * Aenderung an der Datei. Runden und Verfahren haengen an `VOK_GEHEIM_FASSUNG`
 * und stehen NICHT in der Datei: eine praeparierte koennte sonst Milliarden
 * Runden verlangen. Aussen steht nichts ueber den Inhalt, auch keine Anzahl. */
const VOK_GEHEIM = "vokabular-verschluesselt";
const VOK_GEHEIM_FASSUNG = 1;
const VOK_RUNDEN = 600000;
const VOK_PASSWORT_MINDESTENS = 12;

/* Es gibt sie nur auf `https` und auf dem eigenen Geraet. Ein Server ohne
 * `https` sichert wie bis 3.1.0 im Klartext, mit Rueckfrage. */
function krypto() {
  return (window.crypto && window.crypto.subtle) || null;
}

async function vokSchluesselAus(passwort, salz) {
  // NFKC: ein «ü» vom Mac und eines von Windows sind sonst zwei Passwoerter.
  const roh = new TextEncoder().encode(passwort.normalize("NFKC"));
  const grund = await krypto().importKey("raw", roh, "PBKDF2", false, ["deriveKey"]);
  return krypto().deriveKey(
    { name: "PBKDF2", hash: "SHA-256", salt: salz, iterations: VOK_RUNDEN },
    grund, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}

function zuBase64(bytes) {
  let text = "";
  for (let i = 0; i < bytes.length; i += 8192) {
    text += String.fromCharCode(...bytes.subarray(i, i + 8192));
  }
  return btoa(text);
}
function ausBase64(text) {
  return Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
}

async function vokabularVerschluesseln(inhalt, passwort) {
  const salz = window.crypto.getRandomValues(new Uint8Array(16));
  const nonce = window.crypto.getRandomValues(new Uint8Array(12));
  const daten = await krypto().encrypt(
    { name: "AES-GCM", iv: nonce }, await vokSchluesselAus(passwort, salz),
    new TextEncoder().encode(JSON.stringify(inhalt)));
  return {
    maschera: VOK_GEHEIM, fassung: VOK_GEHEIM_FASSUNG, verfahren: "AES-256-GCM, PBKDF2-SHA256",
    salz: zuBase64(salz), nonce: zuBase64(nonce), daten: zuBase64(new Uint8Array(daten)),
  };
}

/* Gibt den Inhalt zurueck, `null` bei falschem Passwort oder einer
 * veraenderten Datei: GCM kann beides nicht unterscheiden. */
async function vokabularEntschluesseln(o, passwort) {
  let roh;
  try {
    roh = await krypto().decrypt(
      { name: "AES-GCM", iv: ausBase64(o.nonce) },
      await vokSchluesselAus(passwort, ausBase64(o.salz)), ausBase64(o.daten));
  } catch (e) { return null; }
  // Das Passwort stimmt; ist der Inhalt keine JSON-Datei, sagt es `pruefeVokabular`.
  try { return JSON.parse(new TextDecoder().decode(roh)) || {}; } catch (e) { return {}; }
}

/* Ein neues Passwort, zweimal eingetippt: ein Tippfehler machte die Datei
 * fuer immer unlesbar. `null` heisst abgebrochen, "" ohne Passwort. */
async function neuesPasswort(n) {
  const s = t();
  let satz = s.vokPasswort.replace("{}", String(n));
  for (;;) {
    const erstes = await passwortFrage(satz);
    if (!erstes) return erstes;
    if (erstes.length < VOK_PASSWORT_MINDESTENS) { satz = s.vokPasswortKurz; continue; }
    const zweites = await passwortFrage(s.vokPasswortNochmals);
    if (zweites === null) return null;
    if (zweites === erstes) return erstes;
    satz = s.vokPasswortUngleich;
  }
}

async function vokabularSichern() {
  if (!hatWoerterbuch()) return;
  // Festhalten, was gesichert wird: waehrend der Fragen kann sich der Lauf aendern.
  const inhalt = vokabularDatei();
  const passwort = krypto() ? await neuesPasswort(inhalt.eintraege) : "";
  if (passwort === null) return;
  if (!passwort && !(await frage(t().sichernWarnung.replace("{}", String(inhalt.eintraege))))) return;
  const datei = passwort ? await vokabularVerschluesseln(inhalt, passwort) : inhalt;
  const blob = new Blob([JSON.stringify(datei, null, 2)], { type: "application/json" });
  blobSichern(blob, "maschera-vokabular-" + (passwort ? "verschluesselt-" : "klartext-") + zeitstempel() + ".json");
}

function laengeBase64(wert) {
  if (typeof wert !== "string" || !/^[A-Za-z0-9+/]+={0,2}$/.test(wert)) return -1;
  try { return ausBase64(wert).length; } catch (e) { return -1; }
}

/* Eine verschluesselte Datei oeffnen: fragt, bis das Passwort stimmt. Gibt den
 * Inhalt zurueck oder `null`, dann ist schon gesagt, warum. */
async function vokabularOeffnen(o) {
  const s = t();
  // Die Laengen in Bytes: 16 Salz, 12 Nonce, und GCM haengt 16 an die Daten.
  // Eine gekuerzte Datei sagte sonst bei jedem Versuch, das Passwort sei falsch.
  const heil = laengeBase64(o.salz) === 16 && laengeBase64(o.nonce) === 12 && laengeBase64(o.daten) > 16;
  const grund = o.fassung !== VOK_GEHEIM_FASSUNG ? s.vokFassung.replace("{}", String(o.fassung))
    : !heil ? s.vokKaputt : !krypto() ? s.vokOhneHttps : null;
  if (grund) { meldeKopf("meldung-vok", grund); return null; }
  let satz = s.vokPasswortFrage;
  for (;;) {
    const passwort = await passwortFrage(satz);
    if (passwort === null) return null;
    const inhalt = await vokabularEntschluesseln(o, passwort);
    if (inhalt) return inhalt;
    satz = s.vokPasswortFalsch;
  }
}

/* ⚠️ **Ganz oder gar nicht.** Ein Teilimport hiesse: die Rueckwandlung
 * laeuft, ersetzt aber nur einen Teil, und der Rest bleibt als Platzhalter
 * im fertigen Text stehen, ohne dass jemand weiss warum. Lieber ablehnen und
 * begruenden — dieselbe Haltung wie `PUT /api/regeln`, das prueft, bevor es
 * schreibt. Gibt den Grund zurueck oder null, wenn alles stimmt. */
function pruefeVokabular(o) {
  const s = t();
  if (!o || typeof o !== "object" || Array.isArray(o)) return s.vokFalsch;
  if (o.maschera !== "vokabular") return s.vokFremd;
  if (o.fassung !== VOK_FASSUNG) {
    return s.vokFassung.replace("{}", String(o.fassung));
  }
  const wb = o.woerterbuch;
  if (!wb || typeof wb !== "object" || Array.isArray(wb)) return s.vokKein;
  for (const ph of Object.keys(wb)) {
    if (!VOK_PH_RE.test(ph)) return s.vokSchluessel.replace("{}", ph);
    if (typeof wb[ph] !== "string") return s.vokWert.replace("{}", ph);
  }
  if (o.maskiert != null && typeof o.maskiert !== "string") return s.vokText;
  return null;
}

/* Ersetzt, statt zusammenzufuehren — und wirft dabei die Spannen weg. Ein
 * eingelesenes Woerterbuch gehoert zu einem anderen Lauf; die alten Spannen
 * zeigten auf Stellen im alten Text. Zusammenfuehren erzeugte stille
 * Kollisionen: `[FULLNAME_1]` zweimal mit verschiedenen Werten. Was bleibt,
 * ist `z.orig` — den Text im Eingabefeld wirft niemand ungefragt weg.
 */
function uebernimmVokabular(o) {
  // Ein hochgeladenes Woerterbuch ersetzt den maskierten Text — was im
  // Schreibfeld stand, gehoert nicht mehr dazu.
  z.bearbeiten = false;
  z.antwort = {
    maskiert: typeof o.maskiert === "string" ? o.maskiert : "",
    original: null,
    spans: [],
    woerterbuch: { ...o.woerterbuch },
    verworfen: [],
    hinweise: [],
    kennzahlen: null
  };
  return Object.keys(z.antwort.woerterbuch).length;
}

function vokabularEinlesen(datei) {
  const leser = new FileReader();
  leser.onerror = () => meldeKopf("meldung-vok", t().vokKaputt);
  leser.onload = async () => {
    let o = null;
    try { o = JSON.parse(String(leser.result)); }
    catch (e) { meldeKopf("meldung-vok", t().vokKaputt); return; }
    if (o && o.maschera === VOK_GEHEIM) {
      o = await vokabularOeffnen(o);
      if (!o) return;
    }
    const grund = pruefeVokabular(o);
    if (grund) { meldeKopf("meldung-vok", grund); return; }
    // Erst pruefen, dann fragen: wer eine kaputte Datei erwischt, soll
    // nicht vorher entscheiden muessen, ob er sein Woerterbuch dafuer
    // hergibt.
    if (!(await verwerfenOk())) return;
    const n = uebernimmVokabular(o);
    // ⚠️ Neu zeichnen. `meldeKopf()` zeichnet nicht (anders als frueher
    // `meldeVok()`): ohne diese Zeile stand das Vokabular im Speicher und
    // erschien erst beim naechsten zufaelligen Neuzeichnen, 10 bis 17
    // Sekunden spaeter.
    zeichne();
    meldeKopf("meldung-vok", t().vokGeladen.replace("{}", String(n)));
  };
  leser.readAsText(datei);
}

export { blobSichern, meldeKopf, meldeVok, textHerunter, vokabularEinlesen, vokabularSichern,
  vokabularEntschluesseln, vokabularOeffnen, vokabularVerschluesseln,
  zeichneRueckgaengig, zeitstempel };
