/* MASCHERA, Oberflaeche: Kopf und Fuss einpassen, Marken, Anleitung, Willkommen, der Start und die Ausfuhr fuer die Pruefung.
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`.
 */

"use strict";

import { I18N } from "./texte.js";
import { $, el, farbe, fehlerText, fokusZurueck, gruppenSetzen, holeEinstellungen, holeTags,
        holeZustand, meldungsZeile, oberflaecheSetzen, setzeEinstellungen, t, typOf,
        z } from "./grund.js";
import { KNOPFBILDER, MENUEBILDER, zeichenSinnbild } from "./sinnbilder.js";
import { knopftippEinrichten, platzhalter } from "./maskentext.js";
import { zeichneBeschriftung } from "./karten.js";
import { dialogVonOben, ladeEinstellungen, ladeVorlagen, ladeVorlieben } from "./einstellungen.js";
import { auchLokal, imEigenenFenster, ladeAdressen, SEITEN } from "./menue.js";
import { gestapelt, knopfTitelSetzen, zeichne } from "./ansicht.js";
import { messeRollbalken } from "./rollbalken.js";
import { abgleichOrig, verbinde } from "./verbinde.js";
import { feldSchienenEinrichten } from "./feldschiene.js";

async function ladeTags() {
  try {
    const d = await holeTags(z.sprache);
    z.tags = {};
    for (const e of (d.tags || d || [])) {
      if (e && e.tag) z.tags[e.tag] = e;
    }
    gruppenSetzen(d.gruppen);
    oberflaecheSetzen(d);
  } catch (e) { z.tags = {}; gruppenSetzen([]); oberflaecheSetzen(null); }
}

/* Nebenknoepfe nur so lange mit Wort, wie der Fuss auf eine Zeile passt
 * (seit 2.1, Feedback 20.10.2026). Gemessen statt geschaetzt: erst ohne
 * `.eng` legen, dann pruefen, ob ein Kind in eine zweite Zeile rutscht oder
 * der Fuss ueberlaeuft. Ein Fuss in Spaltenrichtung (05 gestapelt) steht
 * absichtlich untereinander und zaehlt nicht.
 */
function fussEinpassen() {
  // `--zeilen`: ein Fuss, der gewollt zwei Zeilen hat
  // (02 einspaltig), passt, solange es nicht mehr werden.
  const passt = (f) => {
    const kinder = [...f.children].filter((k) => k.offsetWidth > 0);
    if (!kinder.length) return true;
    const zeilen = parseInt(getComputedStyle(f).getPropertyValue("--zeilen"), 10) || 1;
    const oben = new Set();
    for (const k of kinder) {
      if (![...oben].some((o) => Math.abs(o - k.offsetTop) <= 2)) oben.add(k.offsetTop);
    }
    return oben.size <= zeilen && f.scrollWidth <= f.clientWidth + 1;
  };
  // Der Fuss des Vokabulars zaehlt mit (seit 2.5, Feedback 27.11.2026):
  // gestapelt traegt er drei Knoepfe, und die Zeile brach um. Wie lang die
  // Woerter sind, haengt an der Sprache; deshalb gemessen.
  for (const f of document.querySelectorAll(".fuss, .vokabular-fuss")) {
    f.classList.remove("eng");
    const gerankt = [...f.querySelectorAll("[data-rang]")];
    for (const k of gerankt) k.classList.remove("kurz");
    if (getComputedStyle(f).flexDirection === "column") continue;
    if (passt(f)) continue;
    // Rangfolge: der Hauptknopf behaelt sein Wort am
    // laengsten, dann Kopieren (Rang 2), dann Leeren und Herunterladen (3
    // und 4). Bearbeiten (5) gibt sein Wort zuerst ab, der Knopf fuer das
    // maskierte Dokument (1) zuletzt: er ist der Grund, eine Datei abzulegen. Gekuerzt wird von hinten, Rang um Rang, und
    // nach jedem Schritt neu gemessen.
    let fertig = false;
    const gekuerzt = [];
    for (const rang of ["5", "4", "3", "2", "1"]) {
      const diese = gerankt.filter((k) => k.dataset.rang === rang);
      if (!diese.length) continue;
      for (const k of diese) k.classList.add("kurz");
      gekuerzt.push(diese);
      if (passt(f)) { fertig = true; break; }
    }
    // Zurueckgeben, was nichts gebracht hat: in einem
    // Fuss mit zwei Zeilen kuerzte die zweite Zeile auch die Knoepfe der
    // ersten, die selbst Platz hatten. Vom wichtigsten Rang her versuchen.
    if (fertig) {
      for (const diese of gekuerzt.slice(0, -1).reverse()) {
        for (const k of diese) k.classList.remove("kurz");
        if (!passt(f)) for (const k of diese) k.classList.add("kurz");
      }
    }
    if (!fertig) f.classList.add("eng");
  }
  // Der Splitknopf schmal: ausgeschrieben
  // («PowerPoint mit Tags»), und nur wenn das nicht in seine Haelfte passt,
  // die Endung («PPTX geschwärzt»). Der ganze Satz steht im Tooltip.
  const dokKurz = $("herunter-dokument-kurz");
  const ersatz = dokKurz.getAttribute("data-ersatz");
  if (ersatz) {
    dokKurz.textContent = dokKurz.getAttribute("data-voll");
    if (dokKurz.offsetWidth && dokKurz.scrollWidth > dokKurz.clientWidth + 1) {
      dokKurz.textContent = ersatz;
    }
  }
  // Was jetzt gekuerzt ist, bekommt seinen Tooltip; was wieder Platz hat,
  // verliert ihn.
  knopfTitelSetzen();
}
let fussGeplant = false;
function fussEinpassenBald() {
  if (fussGeplant) return;
  fussGeplant = true;
  // Die Kopfzeile mit: ein Sprachwechsel aendert ihre Breite, nicht ihre
  // Groesse, und ihr Beobachter merkte es nicht.
  setTimeout(() => { fussGeplant = false; fussEinpassen(); kopfEinpassen(); }, 0);
}

/* Jedes Suchfeld bekommt ein kleines Kreuz zum Leeren, sobald etwas darin
 * steht; es steht dort, wo sonst die Lupe ist. Ein
 * `input` hat keine Kinder, deshalb eine Huelle, die die Lage des Feldes
 * uebernimmt. `suchStand()` nach jedem Setzen von aussen aufrufen.
 */
function suchStand(feld) {
  const h = feld && feld.parentElement;
  if (h && h.classList && h.classList.contains("suchhuelle")) {
    h.classList.toggle("voll", !!feld.value);
  }
}
function suchfeldMitKreuz(feld) {
  if (!feld || !feld.parentNode || typeof feld.parentNode.insertBefore !== "function") return;
  if (feld.parentElement && feld.parentElement.classList
      && feld.parentElement.classList.contains("suchhuelle")) return;
  const huelle = el("span", "suchhuelle");
  feld.parentNode.insertBefore(huelle, feld);
  huelle.append(feld);
  const x = el("button", "kreuz such-leeren");
  x.type = "button";
  x.title = t().suchLeeren;
  x.setAttribute("aria-label", t().suchLeeren);
  x.append(zeichenSinnbild("schliessen", KNOPFBILDER));
  // Den Fokus im Feld lassen: weitertippen soll gleich gehen.
  x.addEventListener("mousedown", (e) => e.preventDefault());
  x.addEventListener("click", (e) => {
    e.stopPropagation();
    feld.value = "";
    feld.dispatchEvent(new Event("input", { bubbles: true }));
    suchStand(feld);
    const neu = feld.id ? $(feld.id) : feld;
    if (neu) neu.focus();
  });
  huelle.append(x);
  feld.addEventListener("input", () => suchStand(feld));
  suchStand(feld);
}

/* Die Kopfzeile in Stufen einpassen. Vorrang hat
 * die Wortmarke mit Schrift, danach die Sprachwahl als Knopfreihe. Passt
 * nicht alles, wird zuerst die Sprachwahl zum Pulldown, erst dann faellt
 * der Schriftzug. Gemessen wird die Summe der beiden Seiten gegen die
 * verfuegbare Breite, nach jeder Stufe neu.
 */
function kopfEinpassen() {
  const kopf = $("kopfzeile");
  if (!kopf) return;
  const links = kopf.querySelector(".links");
  const rechts = kopf.querySelector(".rechts");
  if (!links || !rechts) return;
  // In der Teststufe steht mittig «TEST». Dann muss jede Seite in ihre
  // Haelfte passen, abzueglich der halben Breite des Schriftzugs.
  const test = $("teststufe-marke");
  const passt = () => {
    const st = getComputedStyle(kopf);
    const lueke = parseFloat(st.columnGap) || 0;
    const platz = kopf.clientWidth - parseFloat(st.paddingLeft)
      - parseFloat(st.paddingRight) - lueke;
    const mitte = test && test.offsetWidth > 0 ? test.offsetWidth + 2 * lueke : 0;
    if (!mitte) return links.scrollWidth + rechts.scrollWidth <= platz;
    const haelfte = (platz + lueke - mitte) / 2;
    return links.scrollWidth <= haelfte && rechts.scrollWidth <= haelfte;
  };
  // ⚠️ Waehrend des Messens darf die Kopfzeile nicht ueber den Rand ragen
  // (Handytest 20.11.2026). Ohne die Kuerzungen ist sie breiter als ein
  // Handy; die Seite wurde dann fuer einen Augenblick breiter, der Browser
  // zoomte heraus und setzte die Rollposition neu, 1534 auf 1120 px, bei
  // jedem Neuzeichnen. `scrollWidth` misst den Inhalt auch so.
  const ueberlauf = kopf.style.overflow;
  kopf.style.overflow = "hidden";
  try {
    kopfStufen(kopf, passt);
  } finally {
    kopf.style.overflow = ueberlauf;
  }
}

function kopfStufen(kopf, passt) {
  kopf.classList.remove("sprache-klein", "ohne-marke", "ohne-spruch",
                        "ohne-test", "ohne-lokal");
  if (passt()) return;
  // Seit 23.10.2026 auch ausserhalb der Teststufe nach Platz: zuerst «100% lokal», dann der Spruch neben der Wortmarke.
  kopf.classList.add("ohne-lokal");
  if (passt()) return;
  kopf.classList.add("ohne-spruch");
  if (passt()) return;
  // Teststufe: danach «TEST»; erst dann die Stufen, die es auch sonst gibt.
  const wurzelKl = document.documentElement && document.documentElement.classList;
  if (wurzelKl && wurzelKl.contains("teststufe")) {
    kopf.classList.add("ohne-test");
    if (passt()) return;
  }
  kopf.classList.add("sprache-klein");
  if (passt()) return;
  kopf.classList.add("ohne-marke");
}

/* Nicht nur bei `zeichne()` und `resize` messen. Die Breite eines Fusses aendert
 * sich auch, wenn die Schriften fertig geladen sind oder eine Kachel ihre
 * Breite ohne Fensteraenderung verschiebt. Deshalb ein Beobachter je Fuss
 * und ein Lauf, sobald die Schriften da sind. Ohne Beobachter (alte
 * Browser, die Pruefung) bleibt es bei den zwei anderen Anlaessen.
 */
function fussBeobachten() {
  if (typeof ResizeObserver === "function") {
    const beob = new ResizeObserver(fussEinpassenBald);
    for (const f of document.querySelectorAll(".fuss, .vokabular-fuss")) {
      beob.observe(f);
    }
    if ($("kopfzeile")) new ResizeObserver(kopfEinpassen).observe($("kopfzeile"));
  }
  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(fussEinpassenBald);
    document.fonts.ready.then(kopfEinpassen);
  }
  kopfEinpassen();
}

/* Die Teststufe sieht man sofort (seit 2.1, Feedback 21.10.2026): gelbe
 * Kopfzeile und ein Favicon mit «T». Es sagt der Server (`teststufe` in
 * `/api/zustand`): eine Fassung `X.Y.Z-test.N` oder die Testumgebung selbst,
 * die nach einem Release dessen Stand behaelt (Rueckmeldung 23.12.2026).
 */
function teststufeZeigen(ist) {
  if (ist !== true) return;
  document.documentElement.classList.add("teststufe");
  const icon = document.querySelector('link[rel="icon"]');
  if (icon) icon.setAttribute("href", "maske-test.svg");
  kopfEinpassen();
}

/* MARKEN «SCHON GESEHEN» (seit 2.2).
 *
 * Im Browser liegt eine Marke im `localStorage`: auf dem Server teilten sich
 * sonst alle Nutzer eine Marke. Sie traegt keinen Inhalt, nur «gesehen».
 *
 * Im EIGENEN FENSTER genuegt das nicht: pywebview startet ohne Angabe im
 * privaten Modus (`webview.start(private_mode=True)` ist die Vorgabe) und
 * vergisst den Speicher bei jedem Neustart. Dort leuchtete «Beispiel» von
 * 2.1 an bei jedem Start. Deshalb liegen die Marken dort in den
 * Einstellungen (`marken`), die nur einem Anwender gehoeren.
 *
 * Fehlt der Speicher (privates Fenster, gesperrt), gilt die Marke als nicht
 * gesetzt; das ist harmlos, es erscheint nur wieder.
 */
const MARKE_SPEICHER = {
  beispiel: "maschera.beispielGesehen",
  willkommen: "maschera.willkommenAus",
  anleitung: "maschera.anleitungAus",
};
function markeGesetzt(name) {
  if (imEigenenFenster()) return z.marken.includes(name);
  try { return window.localStorage.getItem(MARKE_SPEICHER[name]) === "1"; }
  catch (e) { return false; }
}
async function markeSetzen(name, an) {
  if (imEigenenFenster()) {
    z.marken = z.marken.filter((m) => m !== name);
    if (an) z.marken.push(name);
    // Lesen, aendern, schreiben, wie bei `merkeFenster()`: ein `PUT` mit
    // einem Feld setzte alle anderen auf die Vorgabe.
    try {
      const d = await holeEinstellungen();
      d.marken = z.marken.slice();
      await setzeEinstellungen(d);
    } catch (e) { /* nicht gemerkt, erscheint beim naechsten Start wieder */ }
    return;
  }
  try {
    if (an) window.localStorage.setItem(MARKE_SPEICHER[name], "1");
    else window.localStorage.removeItem(MARKE_SPEICHER[name]);
  } catch (e) { /* kein Speicher: beim naechsten Start wieder */ }
}

/* Mit oder ohne Tags in der heruntergeladenen Datei (seit 3.0.0, Entscheid
 * 12.12.2026: gemerkt). Wie die Marken: im eigenen Fenster in den
 * Einstellungen (`dokument_tags`), im Browser im lokalen Speicher, damit sich
 * die Nutzer eines Servers die Wahl nicht teilen.
 */
const TAGS_SPEICHER = "maschera.dokumentOhneTags";
function tagsLesen() {
  if (imEigenenFenster()) return;
  try { z.dokumentTags = window.localStorage.getItem(TAGS_SPEICHER) !== "1"; }
  catch (e) { /* kein Speicher: mit Tags */ }
}
async function tagsMerken(an) {
  z.dokumentTags = !!an;
  if (imEigenenFenster()) {
    try {
      const d = await holeEinstellungen();
      d.dokument_tags = z.dokumentTags;
      await setzeEinstellungen(d);
    } catch (e) { /* nicht gemerkt: beim naechsten Start wieder mit Tags */ }
    return;
  }
  try {
    if (an) window.localStorage.removeItem(TAGS_SPEICHER);
    else window.localStorage.setItem(TAGS_SPEICHER, "1");
  } catch (e) { /* kein Speicher */ }
}

/* Beim allerersten Start leuchtet «Beispiel» (seit 2.1, Feedback
 * 20.10.2026), bis irgendein Knopf geklickt wird — wer MASCHERA zum ersten
 * Mal sieht, soll merken, dass er es ausprobieren kann.
 *
 * Seit 2.2 erst, wenn der Willkommensschirm zu ist; vorher leuchtete es
 * hinter dem Schirm, und der erste Klick darin haette es geloescht.
 */
function beispielLeuchten() {
  if (z.beispielGeprueft) return;
  z.beispielGeprueft = true;
  if (markeGesetzt("beispiel")) return;
  const knopf = $("knopf-beispiel");
  knopf.classList.add("leuchtet");
  const aus = (e) => {
    let k = e.target;
    while (k && k.tagName !== "BUTTON") k = k.parentElement;
    if (!k) return;
    knopf.classList.remove("leuchtet");
    markeSetzen("beispiel", true);
    document.removeEventListener("click", aus, true);
  };
  document.addEventListener("click", aus, true);
}

/* DER WILLKOMMENSSCHIRM (seit 2.2, Entscheide 23.10.2026).
 *
 * Fuenf Staerken und ein Schluss, je Seite Bild, Titel und Text, darunter
 * Punkte als Seitenanzeige. Er erscheint bei jedem Start, bis «Nicht mehr
 * anzeigen» angekreuzt ist; im Burgermenue steht er jederzeit wieder.
 * Texte in `seiten.js`, Bilder unter `willkommen/<sprache>/`. Gebaut mit
 * `el()` und `textContent`, `innerHTML` kommt nicht vor.
 */
/* Unter Qt setzt pywebview `window.pywebview` erst nach dem Laden der
 * Seite und meldet es mit `pywebviewready`. Vorher hielte `markeGesetzt()`
 * das eigene Fenster fuer einen Browser und laese den falschen Speicher.
 * Im Browser kommt das Ereignis nie; dann gilt nach kurzer Zeit «Browser».
 */
function fensterBereit() {
  if (imEigenenFenster() || typeof window === "undefined"
      || !window.addEventListener) return Promise.resolve();
  return new Promise((fertig) => {
    const uhr = setTimeout(fertig, 700);
    window.addEventListener("pywebviewready", () => {
      clearTimeout(uhr); fertig();
    }, { once: true });
  });
}

/* Die vierte Seite der Bedienung: die Reiter ueber 02, nachgebaut aus den
 * Klassen der echten Karte. Laschen buendig auf der Karte,
 * die offene mit dem gruenen Ring; Kopf «02 Maskierter Text» mit Zaehlung;
 * im Fuss oben die Knoepfe des Reiters, darunter «In Prompt», das bleibt. */
const ANL_ZEICHEN = {
  text: ["M4 6h16", "M4 12h16", "M4 18h10"],
  vok: ["M3 6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z",
        "M9 4v16", "M3 10h18", "M3 15h18"],
  stift: ["M12 20h9", "M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"],
  herunter: ["M12 3v13", "m7 11 5 5 5-5", "M4 21h16"],
  kopieren: ["M9 9h11v11H9z", "M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"],
  buchab: ["M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20",
           "M12 6v7m-3-3 3 3 3-3"],
  buchauf: ["M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20",
            "M12 13V6m-3 3 3-3 3 3"],
  pfeil: ["M5 12h14", "m12 5 7 7-7 7"],
};

function reiterSzene(szene, zeiger, ph) {
  const st = t();
  const werte = st.anlReiterWerte || {};
  const n = Object.keys(werte).length;
  const knopf = (klasse, zeichen, wort, art = "button") => {
    const b = el(art, klasse);
    if (art === "button") { b.type = "button"; b.tabIndex = -1; }
    b.append(zeichenSinnbild(zeichen, ANL_ZEICHEN), el("span", "", wort));
    return b;
  };
  const karte = el("div", "anl-reiterkarte");
  const leiste = el("div", "reiter02 anl-reiter");
  const r1 = knopf("reiter anl-r1", "text", st.reiterText, "span");
  const r2 = knopf("reiter anl-r2", "vok", st.vokabular, "span");
  r2.append(el("b", "reiter-zahl", String(n)));
  leiste.append(r1, r2);
  const kasten = el("div", "bereich amzug anl-kasten");
  const kopf = el("div", "bereich-kopf");
  const gruppe = el("div", "titelgruppe");
  gruppe.append(el("span", "bereich-titel", st.maskierterText));
  const satz = (st.anlReiterSatz || "").split(/\{([A-Z_0-9]+)\}/);
  const zahl = el("span", "bereich-zahl anl-zahl");
  zahl.append(el("span", "anl-nur-text", st.zeichenN(satz.join("").length) + " · "
                 + st.davonMaskiert.replace("{}", n)),
              el("span", "anl-nur-vok", st.eintraegeN(n)));
  kopf.append(gruppe, zahl);
  const inhalt = el("div", "anl-reiterinhalt");
  const text = el("div", "anl-text anl-blatt-text");
  for (const [i, teil] of satz.entries()) {
    text.append(i % 2 ? ph(teil) : document.createTextNode(teil));
  }
  const vok = el("div", "anl-vok anl-blatt-vok");
  for (const [name, wert] of Object.entries(werte)) {
    const zeile = el("div", "anl-vokzeile");
    zeile.append(ph(name), el("span", "anl-vokwert", wert));
    vok.append(zeile);
  }
  inhalt.append(text, vok);
  const fuss = el("div", "anl-reiterfuss");
  const oben = el("div", "anl-fussoben");
  const ft = el("div", "anl-nur-text anl-fusszeile");
  ft.append(knopf("imfeld", "stift", st.bearbeiten), knopf("imfeld", "herunter", st.textHerunter),
            knopf("imfeld", "kopieren", st.kopieren));
  const fv = el("div", "anl-nur-vok anl-fusszeile");
  fv.append(knopf("ghostknopf", "buchab", st.herunterladen),
            knopf("ghostknopf", "buchauf", st.hochladen));
  oben.append(ft, fv);
  // «In Prompt uebernehmen» steht unter der Karte, wie
  // in der App, halb breit rechts.
  const prompt = knopf("tat hinaus-weg anl-prompt", "pfeil", st.uebernahme);
  prompt.append(prompt.firstChild);
  const weiter = el("div", "anl-weiter");
  weiter.append(prompt);
  fuss.append(oben);
  kasten.append(kopf, inhalt, fuss);
  karte.append(leiste, kasten, weiter);
  szene.append(karte, zeiger);
  return szene;
}

/* DIE ANLEITUNG (seit 25.11.2026, Feedback): wie man im maskierten Text
 * und im Vokabular maskiert, den Typ aendert und Masken entfernt. Drei
 * Seiten, je eine kleine Szene, die sich in einer Schleife bewegt: der
 * Zeiger faehrt auf ein Wort, das Menue geht auf, das Wort wird zur Maske.
 * Erscheint nach dem ersten Maskieren, bis «Nicht mehr anzeigen» gesetzt
 * ist; im Burgermenue jederzeit. Aufbau wie der Willkommensschirm, gebaut
 * mit `el()` und `textContent`.
 */
function anleitungSzene(nr) {
  // Seit dem Feedback zu Test 2 (25.11.2026) aus DENSELBEN Bausteinen wie
  // die Oberflaeche: Plaketten aus `platzhalter()`, das Menue mit den
  // Klassen von `zeichneKontext`, das Vokabular als `table.vokabular`.
  // Nachgemalt sah es anders aus als das Echte, und wer es wiedererkennen
  // soll, muss es wiedererkennen koennen. Die Lage von Zeiger und Menue
  // misst `anleitungAusrichten()` am Wort, nicht feste Prozente im CSS.
  const st = t();
  const szene = el("div", "anl-szene anl-" + nr);
  szene.inert = true;
  const ph = (text, tag) => {
    const p = platzhalter(text);
    if (tag) { p.textContent = tag; p.classList.add("ph-typ"); }
    return p;
  };
  const menue = (kopfWert, phName, gewaehlt, tags) => {
    const m = el("div", "kontext tagmenu anl-menue");
    const kopf = el("div", "kopf");
    kopf.append(el("div", "wert", kopfWert));
    kopf.append(el("div", "unter", phName
      ? phName + " · " + (st.maskiertDurch || {}).model : st.nichtMaskiert));
    if (phName) kopf.append(el("div", "unter typhinweis", st.typHinweis));
    m.append(kopf);
    const werk = el("div", "werkzeile");
    if (phName) {
      const weg = el("button", "entfernen mit-kreuz");
      weg.type = "button";
      const kreuz = el("span", "marke kreuz");
      kreuz.append(zeichenSinnbild("schliessen", KNOPFBILDER));
      weg.append(kreuz, document.createTextNode(st.maskeWeg));
      werk.append(weg);
    }
    const huelle = el("span", "suchhuelle");
    const feld = document.createElement("input");
    feld.type = "search"; feld.className = "tagsuche suchfeld";
    feld.placeholder = st.suchen; feld.tabIndex = -1;
    huelle.append(feld);
    werk.append(huelle);
    m.append(werk);
    const rollen = el("div", "tagrollen");
    const gk = el("button", "gruppenkopf aufgeklappt");
    gk.type = "button";
    const pfeil = el("span", "pfeil");
    pfeil.append(zeichenSinnbild("hoch", KNOPFBILDER));
    gk.append(document.createTextNode(st.haeufig), pfeil);
    rollen.append(gk);
    for (const tag of tags) {
      const b = el("button", tag === gewaehlt ? "tagwahl anl-wahl" : "tagwahl");
      b.type = "button";
      const jetzt = phName && typOf(phName) === tag;
      b.append(el("span", jetzt ? "marke jetzt" : "marke", jetzt ? "•" : " "));
      const c = farbe(tag);
      const punkt = el("i", "punkt"); punkt.style.background = c[1];
      const name = el("span", "tagname", tag); name.style.color = c[2];
      b.append(punkt, name);
      const bez = (z.tags[tag] || {}).bezeichnung;
      if (bez) b.append(el("span", "bez", bez));
      rollen.append(b);
    }
    m.append(rollen);
    return m;
  };
  const zeiger = el("i", "anl-zeiger");
  if (nr === 3) return reiterSzene(szene, zeiger, ph);
  if (nr === 0 || nr === 1) {
    // Ein Ausschnitt aus 02: derselbe Rahmen, dieselbe Schrift.
    const text = el("div", "anl-text");
    const ziel = el("span", "anl-ziel");
    if (nr === 0) {
      ziel.append(el("span", "anl-wort", "Anna Weber"), ph("FULLNAME_1"));
      text.append(document.createTextNode(st.anlSatz1a), ziel,
                  document.createTextNode(st.anlSatz1b));
      szene.append(text, menue("Anna Weber", null, "FULLNAME",
        ["FULLNAME", "GIVENNAME", "CITY", "DATE"]), zeiger);
    } else {
      const alt = ph("ORG_1"); alt.classList.add("anl-wort");
      ziel.append(alt, ph("JOBTITLE_1"));
      text.append(document.createTextNode(st.anlSatz2a), ziel,
                  document.createTextNode(st.anlSatz2b));
      szene.append(text, menue(st.anlWert2, "ORG_1", "JOBTITLE",
        ["FULLNAME", "ORG", "JOBTITLE", "CITY"]), zeiger);
    }
    return szene;
  }
  // Im Vokabular: Rechtsklick auf die ID, Typ waehlen; dann das Kreuz.
  const rahmen = el("div", "anl-vok");
  const reihe = el("div", "legende-reihe");
  const chip = (wort, n, probe, an) => {
    const b = el("button", "chip");
    b.type = "button";
    b.setAttribute("aria-pressed", String(an));
    const punkt = el("i");
    if (probe) punkt.style.background = farbe(probe)[2];
    b.append(punkt, document.createTextNode(wort + " "), el("b", null, String(n)));
    return b;
  };
  const leg = el("div", "legende");
  leg.append(chip(st.vokAlle, 2, null, true),
             chip((st.gruppen || {}).person || "Person", 2, "FULLNAME", false));
  reihe.append(leg);
  const tab = el("table", "vokabular");
  const kopf = el("tr");
  kopf.append(el("th", null, st.spalteId), el("th", null, st.spalteWert),
              el("th", null, st.spalteTyp), el("th", "vok-weg-kopf"));
  const thead = el("thead"); thead.append(kopf);
  const tbody = el("tbody");
  // «Anna» wechselt von FULLNAME auf GIVENNAME: ein Wechsel, der fachlich
  // stimmt.
  for (const [phName, wert, neu] of [["FULLNAME_1", "Anna", "GIVENNAME_1"],
                                     ["FULLNAME_2", "Weber", null]]) {
    const tr = el("tr", neu ? "anl-zeile1" : "anl-zeile2");
    const td1 = el("td"), td2 = el("td"), td3 = el("td"), td4 = el("td");
    if (neu) {
      const z1 = el("span", "anl-ziel");
      const alt = ph(phName); alt.classList.add("anl-wort");
      z1.append(alt, ph(neu));
      td1.append(z1);
      const z3 = el("span", "anl-ziel");
      const altTyp = ph(phName, typOf(phName)); altTyp.classList.add("anl-wort");
      z3.append(altTyp, ph(neu, typOf(neu)));
      td3.append(z3);
    } else {
      td1.append(ph(phName));
      td3.append(ph(phName, typOf(phName)));
    }
    const feld = document.createElement("input");
    feld.value = wert; feld.tabIndex = -1;
    td2.append(feld);
    const weg = el("button", "imfeld nurbild loeschen vok-weg");
    weg.type = "button";
    weg.append(zeichenSinnbild("schliessen", KNOPFBILDER));
    td4.append(weg);
    tr.append(td1, td2, td3, td4);
    tbody.append(tr);
  }
  tab.append(thead, tbody);
  rahmen.append(reihe, tab);
  szene.append(rahmen, menue("Anna", "FULLNAME_1", "GIVENNAME",
    ["FULLNAME", "GIVENNAME", "CITY", "DATE"]), zeiger);
  return szene;
}

/* Zeiger und Menue an die Stelle, auf die gezeigt wird. Gemessen, sobald
 * das Blatt steht: die Schrift laeuft je Sprache, Skala und Fensterbreite
 * anders, und feste Prozente trafen das Wort nicht.
 * Das Menue geht wie das echte an der Klickstelle auf und bleibt in der
 * Flaeche. Die Werte landen als Variablen; die Keyframes lesen sie. */
function anleitungAusrichten() {
  const buehne = $("anleitung-buehne");
  if (!buehne || typeof buehne.querySelector !== "function") return;
  const szene = buehne.querySelector(".willkommen-blatt.aktiv .anl-szene");
  if (!szene) return;
  const s = szene.getBoundingClientRect();
  if (!s.width || !szene.offsetWidth) return;
  // Blendet der Dialog mit einer Skalierung ein, ist alles Gemessene um
  // denselben Faktor kleiner; die Variablen gelten aber ungeskaliert.
  const k = s.width / szene.offsetWidth;
  const breite = szene.offsetWidth, hoehe = szene.offsetHeight;
  const mitte = (e, fx, fy) => {
    const r = e.getBoundingClientRect();
    return [(r.left - s.left + r.width * fx) / k,
            (r.top - s.top + r.height * fy) / k];
  };
  const setze = (k, v) => szene.style.setProperty(k, Math.round(v) + "px");
  const r1 = szene.querySelector(".anl-r1"), r2 = szene.querySelector(".anl-r2");
  if (r1 && r2) {
    const [ax, ay] = mitte(r1, 0.5, 0.6), [bx, by] = mitte(r2, 0.4, 0.6);
    setze("--ax", ax); setze("--ay", ay); setze("--bx", bx); setze("--by", by);
    setze("--sx", breite * 0.5); setze("--sy", hoehe * 0.88);
    szene.classList.add("bereit");
    return;
  }
  const ziel = szene.querySelector(".anl-ziel");
  const menue = szene.querySelector(".anl-menue");
  const wahl = szene.querySelector(".anl-wahl");
  if (!ziel || !menue || !wahl) return;
  const [zx, zy] = mitte(ziel, 0.5, 0.6);
  const mb = menue.offsetWidth, mh = menue.offsetHeight;
  const mx = Math.max(4, Math.min(zx, breite - mb - 4));
  const my = Math.max(4, Math.min(zy, hoehe - mh - 4));
  // Die Wahl liegt im Menue; ihre Lage gilt erst, wenn das Menue steht.
  const m = menue.getBoundingClientRect(), w = wahl.getBoundingClientRect();
  const wx = mx + (w.left - m.left) / k + Math.min(w.width / k * 0.35, 90);
  const wy = my + (w.top - m.top) / k + w.height / k * 0.55;
  setze("--zx", zx); setze("--zy", zy);
  setze("--mx", mx); setze("--my", my);
  setze("--wx", wx); setze("--wy", wy);
  setze("--sx", breite * 0.08); setze("--sy", hoehe * 0.88);
  const kreuz = szene.querySelector(".anl-zeile2 .vok-weg");
  if (kreuz) {
    const [kx, ky] = mitte(kreuz, 0.5, 0.6);
    setze("--kx", kx); setze("--ky", ky);
  }
  szene.classList.add("bereit");
}

/* Die vierte Seite (Reiter «Text | Vokabular») nur, wo es die Reiter gibt:
 * untereinander. Nebeneinander stehen 02 und das Vokabular ohnehin da. */
function anlSeiten() {
  const alle = t().anlSeiten || [];
  return gestapelt() ? alle : alle.slice(0, 3);
}

function anleitungZeigen(nr) {
  z.anleitungSeite = nr;
  $("anleitung-nie").checked = markeGesetzt("anleitung");
  zeichneAnleitung(0);
  dialogVonOben($("anleitung"), $("anleitung-buehne"));
  // Gleich messen (die Lage steht schon) und nach dem naechsten Bild noch
  // einmal, falls Schrift oder Einblenden die Masse noch verschieben.
  anleitungAusrichten();
  requestAnimationFrame(anleitungAusrichten);
  $("knopf-anleitung-weiter").focus();
}

function anleitungSchliessen() {
  if ($("anleitung").hidden) return;
  $("anleitung").hidden = true;
  fokusZurueck($("anleitung"));
}

function anleitungBlaettern(schritt) {
  const n = anlSeiten().length;
  const neu = Math.max(0, Math.min(n - 1, z.anleitungSeite + schritt));
  if (neu === z.anleitungSeite) return;
  z.anleitungSeite = neu;
  zeichneAnleitung(schritt);
}

function zeichneAnleitung(richtung) {
  const st = t();
  const seiten = anlSeiten();
  const nr = Math.max(0, Math.min(z.anleitungSeite || 0, seiten.length - 1));
  z.anleitungSeite = nr;
  const blaetter = seiten.map(([titel, text], i) => {
    const blatt = el("div", i === nr ? "willkommen-blatt aktiv" : "willkommen-blatt");
    if (i !== nr) blatt.setAttribute("aria-hidden", "true");
    const flaeche = el("div", "willkommen-bild anl-flaeche");
    flaeche.append(anleitungSzene(i));
    const h = el("h2", "willkommen-titel", titel);
    if (i === nr) h.id = "anleitung-titel";
    blatt.append(flaeche, h, el("p", "willkommen-text", text));
    return blatt;
  });
  $("anleitung-buehne").replaceChildren(...blaetter);
  const aktiv = blaetter[nr];
  if (richtung && aktiv) {
    void aktiv.offsetWidth;
    aktiv.classList.add(richtung > 0 ? "von-rechts" : "von-links");
  }
  const punkte = $("anleitung-punkte");
  punkte.replaceChildren();
  seiten.forEach((_, i) => {
    const p = el("button", i === nr ? "punkt aktiv" : "punkt");
    p.type = "button";
    p.setAttribute("aria-label", st.wSeite.replace("{}", String(i + 1)));
    if (i === nr) p.setAttribute("aria-current", "step");
    p.addEventListener("click", () => anleitungBlaettern(i - nr));
    punkte.append(p);
  });
  $("knopf-anleitung-zurueck").disabled = nr === 0;
  $("anleitung-weiter-text").textContent =
    nr === seiten.length - 1 ? st.anlFertig : st.wWeiter;
  $("anleitung-zurueck-text").textContent = st.wZurueck;
  $("anleitung-nie-text").textContent = st.wNie;
  $("knopf-anleitung-zu").title = st.schliessen;
  // Gleich messen (die Lage steht schon) und nach dem naechsten Bild noch
  // einmal, falls Schrift oder Einblenden die Masse noch verschieben.
  anleitungAusrichten();
  requestAnimationFrame(anleitungAusrichten);
}

/* Mit dem Finger blaettern: nach links weiter, nach rechts zurueck. Nur ein
 * deutlich waagrechter Zug mit einem Finger; senkrecht scrollt wie immer. */
const WISCH_MINDESTENS = 48;
function wischen(buehne, blaettern) {
  let von = null;
  buehne.addEventListener("touchstart", (e) => {
    const f = e.touches.length === 1 ? e.touches[0] : null;
    von = f && { x: f.clientX, y: f.clientY };
  }, { passive: true });
  buehne.addEventListener("touchcancel", () => { von = null; }, { passive: true });
  buehne.addEventListener("touchend", (e) => {
    const f = e.changedTouches[0];
    if (!von || !f) return;
    const dx = f.clientX - von.x;
    const dy = f.clientY - von.y;
    von = null;
    if (Math.abs(dx) < WISCH_MINDESTENS || Math.abs(dx) < 1.5 * Math.abs(dy)) return;
    blaettern(dx < 0 ? 1 : -1);
  }, { passive: true });
}

function willkommenSeiten() {
  const w = SEITEN.willkommen || {};
  return w[z.sprache] || w.de || [];
}

/* Beim ersten Start vier Seiten statt acht: was MASCHERA tut, wo es laeuft, wer
 * entscheidet, los (Gemini G29). Alle acht zeigen das Menue und der Knopf auf
 * der letzten Seite. */
const WILLKOMMEN_KURZ = [0, 2, 4, 7];
function willkommenNummern() {
  const alle = willkommenSeiten().map((_, n) => n);
  return z.willkommenKurz ? alle.filter((n) => WILLKOMMEN_KURZ.includes(n)) : alle;
}

function willkommenZeigen(nr, kurz) {
  z.willkommenKurz = kurz === true;
  z.willkommenSeite = nr;
  $("willkommen-nie").checked = markeGesetzt("willkommen");
  zeichneWillkommen(0);
  dialogVonOben($("willkommen"), $("willkommen-buehne"));
  $("knopf-willkommen-weiter").focus();
}

function willkommenSchlussKnoepfe(st, sichtbar) {
  const knoepfe = el("div", "willkommen-schluss");
  const bsp = el("button", "tat haupt");
  bsp.type = "button";
  // Unsichtbare Blaetter sind nicht erreichbar, auch nicht mit Tab.
  if (!sichtbar) bsp.tabIndex = -1;
  bsp.append(el("span", null, st.wBeispiel));
  bsp.addEventListener("click", () => {
    willkommenSchliessen(true);
    $("knopf-beispiel").click();
  });
  knoepfe.append(bsp);
  if (z.willkommenKurz) {
    const alle = el("button", "tat neben");
    alle.type = "button";
    if (!sichtbar) alle.tabIndex = -1;
    alle.append(zeichenSinnbild("buch", MENUEBILDER), el("span", null, st.wAlle));
    alle.addEventListener("click", () => willkommenZeigen(1));
    knoepfe.append(alle);
  }
  // Die Adresse kommt aus `adressen.json`, wie im Burgermenue; hier steht
  // keine zweite.
  const seite = z.adressen.find((e) => e && e.schluessel === "mWebseite");
  if (seite && seite.url) {
    const a = el("a", "tat neben");
    a.href = seite.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    if (!sichtbar) a.tabIndex = -1;
    a.append(zeichenSinnbild("globus", MENUEBILDER),
             el("span", null, seite.url.replace(/^https?:\/\//, "")));
    knoepfe.append(a);
  }
  return knoepfe;
}

/* Der Schluss: Maske und Schriftzug wie im Kopf, in derselben Bildflaeche. */
function willkommenMarke() {
  const flaeche = el("div", "willkommen-bild marke-gross");
  const marke = el("div", "marke");
  marke.append(document.createTextNode("MAS"), el("b", null, "CH"),
               document.createTextNode("ERA"));
  flaeche.append(el("i", "logo"), marke);
  return flaeche;
}

function willkommenBild(nr) {
  const huelle = el("div", "willkommen-bild");
  for (const art of ["hell", "dunkel"]) {
    const bild = el("img", "bild-" + art);
    bild.alt = "";
    bild.decoding = "async";
    // Der Pfad nimmt die Sprache aus der festen Liste, nie den Wert selbst
    // (CodeQL js/xss-through-dom; `z.sprache` ist ohnehin geprueft).
    const sprache = Object.keys(I18N).find((k) => k === z.sprache) || "de";
    bild.src = "willkommen/" + sprache + "/" + nr + "-" + art + ".webp";
    // Fehlt ein Bild, steht der Text allein da statt eines kaputten Symbols.
    bild.addEventListener("error", () => bild.remove());
    huelle.append(bild);
  }
  return huelle;
}

/* Seite «Im Vergleich»: eine echte Tabelle in der Bildflaeche, damit sie auch
 * vorgelesen wird und jede Sprache ihre Zahlen schreibt. Je Werkzeug eine
 * Zeile: mit fuenf Spalten fehlten auf dem Handy zwei. */
function willkommenTabelle(zeilen) {
  const flaeche = el("div", "willkommen-bild mit-tabelle");
  const tab = el("table", "willkommen-tabelle");
  zeilen[0].forEach((_, i) => {
    const tr = el("tr", i === 1 ? "eigen" : null);
    zeilen.forEach((spalte, k) => {
      const zelle = el(i === 0 || k === 0 ? "th" : "td", null, spalte[i]);
      if (i === 0) zelle.scope = "col";
      else if (k === 0) zelle.scope = "row";
      tr.append(zelle);
    });
    tab.append(tr);
  });
  flaeche.append(tab);
  return flaeche;
}

function zeichneWillkommen(richtung) {
  const st = t();
  const alle = willkommenSeiten();
  const nummern = willkommenNummern();
  const seiten = nummern.map((n) => alle[n]);
  if (!seiten.length) return;
  const nr = Math.max(0, Math.min(z.willkommenSeite, seiten.length - 1));
  z.willkommenSeite = nr;
  const letzte = nr === seiten.length - 1;

  // ALLE Seiten liegen uebereinander in derselben Rasterzelle, sichtbar ist
  // nur die aktuelle.
  // So ist der Rahmen genau so hoch wie die laengste Seite, bei jeder
  // Breite und in jeder Sprache, ohne eine gemessene Zahl im CSS.
  const buehne = $("willkommen-buehne");
  const lokal = auchLokal();
  const blaetter = seiten.map(([titelLokal, textLokal, titelServer, textServer, tabelle], i) => {
    const schluss = i === seiten.length - 1;
    // Auf einem Server sagt Seite 3, was dort gilt, mit eigenem Bild.
    const server = !lokal && !!titelServer;
    const titel = server ? titelServer : titelLokal;
    const text = server ? textServer : textLokal;
    const blatt = el("div", i === nr ? "willkommen-blatt aktiv" : "willkommen-blatt");
    if (i !== nr) blatt.setAttribute("aria-hidden", "true");
    // Jede Seite traegt dieselbe Bildflaeche, der Schluss die Maske.
    if (tabelle) blatt.append(willkommenTabelle(tabelle));
    else blatt.append(schluss ? willkommenMarke()
                         : willkommenBild(String(nummern[i] + 1) + (server ? "s" : "")));
    const h = el("h2", "willkommen-titel", titel);
    if (i === nr) h.id = "willkommen-titel";
    blatt.append(h, el("p", "willkommen-text", text));
    if (schluss) blatt.append(willkommenSchlussKnoepfe(st, i === nr));
    return blatt;
  });
  buehne.replaceChildren(...blaetter);
  const aktiv = blaetter[nr];
  if (richtung) {
    void aktiv.offsetWidth;           // die Bewegung neu anstossen
    aktiv.classList.add(richtung > 0 ? "von-rechts" : "von-links");
  }

  const punkte = $("willkommen-punkte");
  punkte.replaceChildren();
  seiten.forEach((_, i) => {
    const p = el("button", i === nr ? "punkt aktiv" : "punkt");
    p.type = "button";
    p.setAttribute("aria-label", st.wSeite.replace("{}", String(i + 1)));
    if (i === nr) p.setAttribute("aria-current", "step");
    p.addEventListener("click", () => willkommenBlaettern(i - nr));
    punkte.append(p);
  });

  $("knopf-willkommen-zurueck").disabled = nr === 0;
  $("willkommen-weiter-text").textContent = letzte ? st.wLos : st.wWeiter;
  $("willkommen-zurueck-text").textContent = st.wZurueck;
  $("willkommen-nie-text").textContent = st.wNie;
  const zu = $("knopf-willkommen-zu");
  zu.title = st.schliessen;
  zu.setAttribute("aria-label", st.schliessen);
}

function willkommenBlaettern(schritt) {
  if (!schritt) return;
  const n = willkommenNummern().length;
  const ziel = z.willkommenSeite + schritt;
  if (ziel < 0 || ziel >= n) return;
  z.willkommenSeite = ziel;
  zeichneWillkommen(schritt);
}

/* `mitBeispiel`: der Schirm schliesst ueber «Beispiel ausprobieren». Dann
 * leuchtet «Beispiel» nicht mehr, der Klick darauf folgt ja gleich. */
function willkommenSchliessen(mitBeispiel) {
  if ($("willkommen").hidden) return;
  $("willkommen").hidden = true;
  fokusZurueck($("willkommen"));
  if (mitBeispiel) {
    z.beispielGeprueft = true;
    markeSetzen("beispiel", true);
  } else {
    beispielLeuchten();
  }
}

async function start() {
  verbinde();
  wischen($("willkommen-buehne"), willkommenBlaettern);
  wischen($("anleitung-buehne"), anleitungBlaettern);
  for (const id of ["einst-suche", "vok-suche", "vorlagen-filter"]) {
    suchfeldMitKreuz($(id));
  }
  fussBeobachten();
  knopftippEinrichten();
  // ⚠️ Frueh, aber NACH `verbinde`: der Probeklotz braucht den Koerper.
  // Der gemessene Wert steckt danach in `--rollbalken` und bestimmt den
  // Abstand der Knoepfe in den Textfeldern.
  messeRollbalken();
  feldSchienenEinrichten();
  // Firefox stellt beim Neuladen den Inhalt von Textfeldern wieder her, ohne
  // ein `input`-Ereignis zu feuern. Dann zeigte die Oberflaeche Text, den sie
  // selbst nicht kennt: Zaehler auf 0, MASKIEREN und KOPIEREN grau.
  //
  // Einmal beim Start zu lesen genuegt nicht — die Wiederherstellung passiert
  // erst NACH diesem Skript. Deshalb dreierlei: `autocomplete="off"` im HTML
  // unterbindet sie, `pageshow` faengt den Fall ab, dass der Browser die
  // Seite aus dem Vor-Zurueck-Zwischenspeicher holt, und der Abgleich hier
  // deckt den Rest ab.
  abgleichOrig();
  zeichneBeschriftung();
  // Kein Prozentbalken: solange `Zustand` das Modell laedt, antwortet
  // nichts — der Browser kann nur fragen «schon da?». Eine Zahl waere
  // erfunden. Im Serverbetrieb antwortet es sofort, und der Startbildschirm
  // verschwindet, bevor er gezeichnet ist.
  const bis = Date.now() + 180000;
  while (true) {
    try { z.zustand = await holeZustand(); break; } catch (e) {
      if (Date.now() > bis) {
        // Auch dieser Satz ist Beschriftung, viersprachig — wer den
        // Startbildschirm auf Franzoesisch haengen sieht, soll keine deutsche
        // Fehlermeldung lesen.
        $("start-lage").textContent =
          t().keinStart.replace("{}", fehlerText(e));
        return;
      }
      await new Promise((r) => setTimeout(r, 400));
    }
  }
  // NICHT `.remove`. Der Startbildschirm enthaelt `start-lage`, und
  // `zeichneBeschriftung` beschriftet das bei JEDEM Zeichnen. Entfernt man
  // das Element, wirft der naechste Aufruf mitten in der Funktion — und alles
  // danach bleibt unbeschriftet und unverdrahtet, ohne dass am Server etwas
  // auffaellt.
  // Weg erst nach dem ersten Zeichnen: im Serverbetrieb antwortet `Zustand` sofort, und fuer einen
  // Augenblick stand die ungezeichnete Seite da, alle sechs Karten auf
  // einmal. Bleibt etwas haengen, geht er spaetestens nach fuenf Sekunden.
  const startbildWeg = () => { $("startbild").hidden = true; };
  setTimeout(startbildWeg, 5000);
  // ⚠️ Wer auf 4141 antwortet, ist noch lange nicht MASCHERA.
  if (z.zustand.dienst !== "maschera") {
    startbildWeg();
    // `falscherDienst` gibt es in allen vier Sprachen — die Portpruefung in den
    // Einstellungen benutzt denselben Satz.
    $("fehler").append(meldungsZeile("fehler-text",
      () => t().falscherDienst.replace("{}", z.zustand.dienst)));
    return;
  }
  $("version").textContent = z.zustand.version
    ? "v" + z.zustand.version : "";
  teststufeZeigen(z.zustand.teststufe);
  // ⚠️ Ein Server, der still ohne Modell laeuft, waere eine Leckquelle mit
  // gruener Anzeige. Der Balken ist nicht wegklickbar, solange es gilt.
  if (z.zustand.ohne_modell) {
    const b = el("div", "warnung", t().ohneModell);
    b.id = "ohne-modell";
    $("warnbereich").append(b);
    document.body.classList.add("ohne-modell");
  }
  // EINSTELLUNGEN ZUERST. `ladeTags()` holt die Tagnamen in `z.sprache`, und
  // die steht erst fest, wenn die gespeicherte Sprache gelesen ist —
  // andersherum kaeme das Tagmenue in der Vorgabesprache.
  await Promise.all([ladeEinstellungen(), ladeVorlieben()]);
  tagsLesen();
  zeichneBeschriftung();
  await ladeTags();
  await ladeVorlagen();
  await ladeAdressen();
  zeichne();
  startbildWeg();
  // Erst jetzt: die Marken stehen in den Einstellungen, und die Adresse der
  // Webseite fuer den Schluss kommt aus `ladeAdressen()`.
  await fensterBereit();
  if (markeGesetzt("willkommen")) beispielLeuchten();
  else willkommenZeigen(0, true);
}

export { anleitungAusrichten, anleitungBlaettern, anleitungSchliessen, anleitungZeigen,
  anlSeiten, fensterBereit, fussEinpassenBald, ladeTags, markeGesetzt, markeSetzen, start,
  suchfeldMitKreuz, suchStand, tagsMerken, willkommenBlaettern, willkommenNummern,
  willkommenSchliessen, willkommenZeigen, zeichneAnleitung, zeichneWillkommen };
