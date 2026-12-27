/* MASCHERA, Oberflaeche: Schrittleiste, Zeichnen, Laufanzeige, Springen, Sprache, Maskieren, Ablage und Tastaturweg.
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`.
 */

"use strict";

import { I18N } from "./texte.js";
import { $, el, t, z } from "./grund.js";
import { zeichneMaskiert } from "./maskentext.js";
import { ausgehend, zeichneBeschriftung, zeichneFinal, zeichneHinaus, zeichneHinweise,
        zeichneVokabular } from "./karten.js";
import { dienstJetzt, merkeSprache, zeichneVorlagen } from "./einstellungen.js";
import { ablagefachMoeglich, imEigenenFenster, zeichneBurger, zeichneDienstmenu,
        zeichneDokumentmenu } from "./menue.js";
import { seitenEnde } from "./rollbalken.js";
import { laufAnzeigen } from "./warten.js";
import { bueroEndung, dateiIstBild, dateiIstBuero, dateiIstPdf, dateiIstText, dokumentDirekt,
        dokumentFormat } from "./lauf.js";
import { kachelGross } from "./grosskachel.js";
import { hatWoerterbuch } from "./leeren.js";
import { fussEinpassenBald, ladeTags } from "./start.js";

/* DIE SCHRITTLEISTE (seit 2.0, Entwurf des UX-Architekten).
 *
 * Sie FOLGT dem Ablauf, statt ihn zu steuern: welcher Schritt dran ist, ergibt
 * sich aus dem Zustand — maskiert? uebernommen? Antwort da? zurueckgewandelt?
 * Ein Klick springt zur Kachel.
 */
const SCHRITT_ZIEL = ["b01", "b02", "b03", "b04", "b05"];

/* Der WEITESTE erreichte Stand zaehlt, nicht der erste fehlende. Wer ohne
 * «Übernahme in Prompt» eine Antwort einpflegt, ist trotzdem bei 05 — vorher
 * blieb der Ring an 02 stehen und Schritt 5 ohne Haken.
 */
function schrittJetzt() {
  if (!(z.antwort && z.antwort.maskiert)) return 0;
  if (z.final) return 5;
  if (String(z.antwort04 || "").trim()) return 3;
  if (z.uebernommen) return 2;
  return 1;
}


/* Der Ring an der Kachel des aktuellen Schritts. Seit 3.0.0 gibt es
 * keine Schrittpillen mehr; der Ring bleibt, er sagt, wo es weitergeht. */
function schrittMitteMarkieren() {
  const jetzt = schrittJetzt();
  // Dieselbe Aussage an der Kachel: angetippt schlaegt aktuell, und der
  // Ring bleibt stehen, bis der Ablauf weiterrueckt.
  const gemeint = Math.min(z.schrittMitte == null ? jetzt : z.schrittMitte,
                           SCHRITT_ZIEL.length - 1);
  SCHRITT_ZIEL.forEach((kennung, i) => {
    const k = $(kennung);
    if (k) k.classList.toggle("amzug", i === gemeint && !z.einpflegenLaeuft);
  });
  // Untereinander ist das Vokabular der zweite Reiter von 02 und traegt
  // denselben Ring.
  // Seit 3.0.0 auch nebeneinander: 02 und Vokabular sind ein Kasten.
  $("bvok").classList.toggle("amzug", $("b02").classList.contains("amzug"));
}

/* ZWEI ANSICHTEN STATT FUENF SCHRITTEN (seit 3.0.0, Umbau vom
 * 18.12.2026). Oft ist die Arbeit nach dem Maskieren fertig; die KI ist ein
 * Weg danach, kein Pflichtschritt. «Maskieren» zeigt 01, 02 und das
 * Vokabular, «Mit KI weiterarbeiten» 03, 04 und 05. Welche Kacheln stehen,
 * entscheidet das CSS ueber `data-ansicht` am Wurzelelement. */
const ANSICHT_VON = { b01: "maske", b02: "maske", bvok: "maske",
                      b03: "ki", b04: "ki", b05: "ki" };

function ansichtZeigen() {
  const ki = z.ansicht === "ki";
  document.documentElement.setAttribute("data-ansicht", ki ? "ki" : "maske");
  $("ansicht-maske").setAttribute("aria-pressed", String(!ki));
  $("ansicht-ki").setAttribute("aria-pressed", String(ki));
  // Erledigt (gruener Haken), wie frueher in der Schrittleiste: die
  // Maskierung, sobald es etwas Maskiertes gibt, die KI mit dem finalen Text.
  // Der gezeigte Schritt traegt stattdessen seinen Kreis.
  const stand = schrittJetzt();
  $("ansicht-maske").classList.toggle("fertig", ki && stand >= 1);
  $("ansicht-ki").classList.toggle("fertig", !ki && stand >= 5);
  // Ohne maskierten Text gibt es in der KI-Ansicht nichts zu tun: Schritt 2 ist bis dahin ausgegraut. `aria-disabled` und
  // NICHT `disabled`: ein Tippen darauf soll noch sagen, was zuerst kommt.
  const gesperrt = !ki && stand < 1;
  $("ansicht-ki").setAttribute("aria-disabled", String(gesperrt));
  if (!gesperrt) $("ki-sperre").hidden = true;
}

/* Tippt man auf den gesperrten Schritt 2: kurz darunter, was zuerst kommt. */
let kiSperreUhr = null;
function kiSperreZeigen() {
  const b = $("ki-sperre");
  b.textContent = t().kiZuerst;
  b.hidden = false;
  clearTimeout(kiSperreUhr);
  kiSperreUhr = setTimeout(() => { b.hidden = true; }, 3500);
}

/* Die Ansicht der Kachel, zu der es geht. Ein Sprung zu 03 (nach «In Prompt
 * uebernehmen») oeffnet die KI-Ansicht, «Neu» die Maskierung. */
function ansichtFuer(kennung) {
  const soll = ANSICHT_VON[kennung];
  if (!soll || soll === z.ansicht) return false;
  z.ansicht = soll;
  ansichtVerlauf();
  ansichtZeigen();
  return true;
}

/* DER ZURUECK-KNOPF DES BROWSERS: die KI-Ansicht ist
 * ein Eintrag im Verlauf, «Zurueck» fuehrt in die Maskierung. Geht es in der
 * App zurueck (Umschalter, «Neu»), wird der Eintrag wieder abgebaut, sonst
 * fuehrte «Zurueck» danach in die KI-Ansicht. Die Seite wird nie verlassen
 * und nichts geladen; der Zustand bleibt, wie er ist. */
let verlaufZurueck = false;
function ansichtVerlauf() {
  if (typeof history === "undefined" || !history.pushState) return;
  const dort = history.state && history.state.ansicht === "ki";
  if (z.ansicht === "ki" && !dort) history.pushState({ ansicht: "ki" }, "");
  else if (z.ansicht !== "ki" && dort) { verlaufZurueck = true; history.back(); }
}
function verlaufGefolgt(e) {
  if (verlaufZurueck) { verlaufZurueck = false; return; }
  const soll = e.state && e.state.ansicht === "ki" ? "ki" : "maske";
  if (soll === z.ansicht) return;
  z.ansicht = soll;
  ansichtZeigen();
  fussEinpassenBald();
  const rollen = rollBehaelter();
  if (gestapelt() && rollen) rollen.scrollTop = 0;
}

function ansichtWaehlen(welche) {
  z.ansicht = welche === "ki" ? "ki" : "maske";
  ansichtVerlauf();
  ansichtZeigen();
  fussEinpassenBald();
  const rollen = rollBehaelter();
  if (gestapelt() && rollen) rollen.scrollTop = 0;
}

function zeichneSchritte() {
  const jetzt = schrittJetzt();
  // Rueckt der Ablauf weiter, gilt wieder der aktuelle Schritt als Ziel.
  if (z.schrittZuletzt !== jetzt) { z.schrittMitte = null; z.schrittZuletzt = jetzt; }
  ansichtZeigen();
  schrittMitteMarkieren();
  // Die Kachel des aktuellen Schritts traegt `.dran`: gestapelt in einem
  // niedrigen Fenster fuellt sie den Bildschirm allein (seit 2.5).
  SCHRITT_ZIEL.forEach((id, i) => {
    if ($(id)) $(id).classList.toggle("dran", i === jetzt);
  });
}

function zeichne() {
  zeichneBeschriftung();
  zeichneSchritte();
  zeichneBurger();
  // Auch das Dienstmenue neu zeichnen, sonst taucht ein neu eingetragener
  // Dienst im Sendeknopf erst nach dem Neuladen auf.
  zeichneDienstmenu();
  zeichneMaskiert();
  zeichneVokabular();
  zeichneVorlagen();
  zeichneHinweise();
  zeichneHinaus();
  const s = t();
  $("zahl-01").textContent = s.zeichenN(z.orig.length);
  const k = (z.antwort && z.antwort.kennzahlen) || null;
  // Ein eingelesenes Vokabular hat keine Kennzahlen — es kommt aus einem
  // anderen Lauf. «0 Zeichen · Maskierter Anteil 0 %» neben 41 Eintraegen
  // behauptete etwas anderes als die Tabelle daneben. Lieber die Laenge
  // zeigen und den Anteil weglassen.
  const mt = (z.antwort && z.antwort.maskiert) || "";
  // Alles, was der Lauf zu sagen hat, steht im Kopf:
  // Laenge, davon maskiert, Dauer. Die Zeile darunter ist weg.
  const teile02 = [s.zeichenN(mt.length)];
  if (k) teile02.push(s.davonMaskiert.replace("{}", String(k.maskiert)));
  if (k && typeof k.dauer_ms === "number") {
    teile02.push(s.inDauer.replace("{}", dauerWort(k.dauer_ms)));
  }
  $("zahl-02").textContent = teile02.join(" · ");
  const w = (z.antwort && z.antwort.woerterbuch) || {};
  const eintraege = s.eintraegeN(Object.keys(w).length);
  $("zahl-vokabular").textContent = k
    ? s.anteilW + " " + Math.round((k.anteil || 0) * 100) + " % · " + eintraege
    : eintraege;
  // Diese Zahlen werden beim Zusammenstauchen als Erstes gekuerzt — sie sind
  // Auskunft, kein Bedienelement. Der volle Text steht im Tooltip.
  $("zahl-vokabular").title = $("zahl-vokabular").textContent;
  $("reiter-vok-zahl").textContent = String(Object.keys(w).length);
  $("zahl-02").title = $("zahl-02").textContent;
  $("knopf-maskieren").disabled = z.laeuft || !z.orig.trim();
  $("knopf-kopieren").disabled = !z.antwort;
  $("knopf-vok-herunter").disabled = !hatWoerterbuch();
  $("knopf-vorlage-sichern").disabled = !z.prompt.trim();
  $("schalter-fenster").setAttribute("aria-checked",
                                     String(z.eigenesFenster));
  $("schalter-tray").setAttribute("aria-checked", String(z.tray));
  $("schalter-widget").setAttribute("aria-checked",
                                    String(z.fenstermodus === "widget"));
  // Nur im eigenen Fenster: Ablagefach, Fenstermass und die Server-
  // einstellungen. Ein Schalter, der sich bedienen laesst und nichts
  // bewirkt, ist schlimmer als keiner. Also ausblenden statt grau setzen:
  // grau wirft die Frage auf, wie man es einschaltet.
  //
  // Der ganze Abschnitt «Allgemein» geht mit; sonst stuende eine
  // Ueberschrift ueber einem Satz, der von einem Neustart spricht, und
  // darunter nichts.
  //
  // Der Abschnitt «Server» ebenso: Adresse und Port liest nur
  // `app/fenster.py`, beim Start. Im Browser ist die Seite bereits vom
  // Dienst ausgeliefert, den sie einstellen wuerde — eine Aenderung wirkte
  // dort nie.
  //
  // `.einst-schalterzeile` traegt `display: flex`, und das schlaegt das
  // `[hidden]` des Browsers. Die Gegenregel steht im CSS; Punkt 64 prueft
  // sie fuer jedes Element, dessen `hidden` hier gesetzt wird.
  for (const kennung of ["teil-allgemein", "zeile-widget",
                         "einst-fenster-hilfe", "teil-server"]) {
    $(kennung).hidden = !imEigenenFenster();
  }
  $("zeile-tray").hidden = !ablagefachMoeglich();
  // Nur wo der Dienst den Schalter kennt (`/api/zustand`), also im Fenster.
  $("teil-schnittstelle").hidden =
    !(z.zustand && z.zustand.schnittstelle_schalter === true);
  $("schalter-schnittstelle").setAttribute("aria-checked",
                                           String(z.schnittstelleAn));
  $("knopf-schluessel-neu").hidden = !z.schnittstelleAn;
  // «Einfuegen» in Bereich 04 gibt es nur im eigenen Fenster.
  //
  // Der Knopf ruft `navigator.clipboard.readText()`, und das ist der Seite
  // im Browser gesperrt — Chrome fragt um Erlaubnis, Firefox gibt es gar
  // nicht heraus. Im eigenen Fenster ist es ausdruecklich erlaubt.
  //
  // Ausblenden und nicht grau setzen. Der Weg im Browser ist Ctrl+V oder
  // das native Rechtsklickmenue.
  $("knopf-einfuegen-antwort").hidden = !imEigenenFenster();
  $("knopf-kopieren-orig").disabled = !z.orig.trim();
  $("knopf-kopieren-prompt").disabled = !z.prompt.trim();
  // ZWEI Ansichten in EINEM Kasten, und sie schliessen einander aus: die
  // gesetzte Ansicht und das Schreibfeld zum Korrigieren. Der «Weg zurueck»
  // als dritte ist seit 2.1 weg;
  // zurueck geht es ueber 04.
  const bearbeitet = z.bearbeiten && !!z.antwort;
  $("maskiert").hidden = bearbeitet;
  $("maskiert-feld").hidden = !bearbeitet;
  $("knopf-bearbeiten").disabled = !(z.antwort && z.antwort.maskiert);
  $("knopf-bearbeiten").classList.toggle("aktiv", bearbeitet);
  $("knopf-uebernahme").disabled = !(z.antwort && z.antwort.maskiert);
  zeichneFinal();
  $("knopf-einpflegen04").disabled =
    !z.antwort04.trim() || !hatWoerterbuch();
  // Seit 2.1 stehen die Leerknoepfe immer da und sind grau, solange nichts
  // zu leeren ist — ein Knopf, der erscheint und
  // verschwindet, verschiebt seine Nachbarn im Fuss.
  $("knopf-leeren-antwort").disabled = !z.antwort04.trim();
  $("knopf-datei-antwort").disabled = !hatWoerterbuch();
  $("knopf-leeren-orig").disabled = !z.orig.trim();
  $("knopf-leeren-prompt").disabled = !z.prompt.trim();
  $("knopf-herunter-mask").disabled = !(z.antwort && z.antwort.maskiert);
  // Word direkt (seit 3.0.0): ein eigener Knopf, nur solange die Antwort aus
  // der Datei stammt und 01 noch denselben Text zeigt. Seit 3.0.0 ein
  // Splitknopf: links die Datei, wie zuletzt
  // gewaehlt, im Pfeil «mit Tags» und «geschwaerzt». Er ersetzt das Haekchen.
  $("dokgruppe").hidden = !(z.antwort && dokumentDirekt()
    && (z.dateien.length || dateiIstPdf() || dateiIstBild() || dateiIstBuero() || dateiIstText()
        || z.antwort.word));
  if ($("dokgruppe").hidden) $("dokumentmenu").hidden = true;
  const format = dokumentFormat();
  // Immer ausgeschrieben, was kommt: «Word mit
  // Tags» oder «Word geschwaerzt», nie nur «Word».
  $("herunter-dokument-text").textContent = (z.dokumentTags ? t().dokMitTags
    : t().dokGeschwaerzt).replace("{}", format);
  // Mit genug Platz zwei Knoepfe statt des Splitknopfs.
  $("dok-tags-text").textContent = t().dokMitTags.replace("{}", format);
  $("dok-schwarz-text").textContent = t().dokGeschwaerzt.replace("{}", format);
  // Schmal kurz, der ganze Satz bleibt im Tooltip.
  // Ausgeschrieben, auch «PowerPoint»: die Haelfte
  // des Fusses reicht dafuer.
  // Passt das Wort nicht in die Haelfte, setzt `fussEinpassen()` die Endung
  // ein («PPTX geschwärzt»).
  const kurzMuster = z.dokumentTags ? t().dokKurzTags
    : z.dateien.length ? t().dokKurzSchwarzN : t().dokKurzSchwarz;
  const endung = z.dateien.length ? "ZIP" : dateiIstBuero() ? bueroEndung().toUpperCase() : "";
  const kurz = $("herunter-dokument-kurz");
  kurz.textContent = kurzMuster.replace("{}", format);
  kurz.setAttribute("data-voll", kurz.textContent);
  if (endung && endung !== format) {
    kurz.setAttribute("data-ersatz", (z.dokumentTags ? t().dokKurzTags : t().dokKurzSchwarz).replace("{}", endung));
  } else kurz.removeAttribute("data-ersatz");
  $("knopf-dokumentmenu").title = t().tagsTipp;
  $("knopf-dokumentmenu").setAttribute("aria-label", t().dokArt);
  $("knopf-dokumentmenu").setAttribute("aria-expanded",
                                       String(!$("dokumentmenu").hidden));
  zeichneDokumentmenu(format);
  // Der Tooltip sagt kurz, was dieser Knopf jetzt liefert, nur fuer das
  // Format der abgelegten Datei.
  const be = dateiIstBuero() ? bueroEndung() : "";
  const tipp = (t().tippDokument || {})[z.dateien.length ? "zip" : dateiIstText() ? "datei"
    : dateiIstPdf() ? "pdf" : dateiIstBild() ? "bild"
    : be.startsWith("p") ? "pptx" : be.startsWith("x") ? "xlsx" : be ? "odf" : "word"];
  if (tipp) {
    $("knopf-herunter-dokument").title = tipp;
    $("knopf-herunter-dokument").setAttribute("aria-label", tipp);
  }
  const fertig = !!(z.final && z.final.text);
  $("knopf-herunter-final").disabled = !fertig;
  $("knopf-final-kopieren").disabled = !fertig;
  // Der Pfeil daempft mit, aber er wird NICHT deaktiviert: die Dienstwahl
  // ist auch dann sinnvoll, wenn noch nichts zu senden ist — man stellt sie
  // ein, BEVOR man den Text einfuegt. Ein blasser Knopf neben einer
  // kraeftigen Kante saehe aber kaputt aus.
  const nichtsZuSenden = !ausgehend().trim();
  $("knopf-senden").disabled = nichtsZuSenden;
  $("knopf-dienstmenu").classList.toggle("gedaempft", nichtsZuSenden);
  if (!z.sendeUhr) {
    sendeBeschriftung();
  }
  // «Verlaesst Ihr Geraet» und der Dienst stehen im Tooltip des Sendeknopfs,
  // auch waehrend er «Kopiert» zeigt: genau dann geht etwas hinaus. Eine
  // Vorlesehilfe liest den Satz als Beschreibung des Knopfs.
  $("knopf-senden").title = s.zoneHinaus + ". "
    + s.onlineWarnung.replace("{}", dienstJetzt().name);
  // Dasselbe sichtbar, wo es keinen Tooltip gibt (Finger), und ueberall, was
  // lesbar hinausgeht: in einer Firma kann ein Name stecken (Gemini G35).
  $("senden-aussen").textContent = $("knopf-senden").title;
  $("senden-aussen").hidden = nichtsZuSenden;
  // Was der letzte Lauf lesbar liess; ohne Ergebnis, was eingestellt ist.
  const lesbar = (z.antwort && z.antwort.ohne) || z.klartext || [];
  $("senden-klartext").textContent = s.lesbarHinaus.replace("{}", lesbar.join(", "));
  $("senden-klartext").hidden = nichtsZuSenden || !lesbar.length;
  $("maskiert").classList.toggle("istleer", !z.antwort);
  fussEinpassenBald();
}

/* REITER «MASKIERT | VOKABULAR».
 * Untereinander standen 02 und das Vokabular als zwei Kacheln, und wer im
 * Vokabular korrigierte, musste weit rollen. Seit test.28 ist jeder Reiter die GANZE Karte, genau wie dreispaltig, mit
 * eigenem Kopf und Fuss; die andere ist ausgeblendet (`data-reiter` am
 * Raster, das CSS entscheidet nur untereinander). In test.27 wanderte das
 * Vokabular in 02 und teilte dessen Fuss: «Bearbeiten» und «Text
 * herunterladen» standen dann unter dem Vokabular, wo sie nichts bedeuten.
 * Die untere Zeile (Splitknopf, «In Prompt») bleibt dagegen gleich. */
function reiterZeigen() {
  const vok = z.reiter === "vok";
  $("raster").setAttribute("data-reiter", vok ? "vok" : "text");
  // Splitknopf und «In Prompt» wandern nicht mehr:
  // sie stehen unter beiden Karten in `#weiterleiste`.
  $("reiter-text").setAttribute("aria-selected", String(!vok));
  $("reiter-vok").setAttribute("aria-selected", String(vok));
  schrittMitteMarkieren();
}

function reiterWaehlen(welcher) {
  z.reiter = welcher === "vok" ? "vok" : "text";
  reiterZeigen();
  fussEinpassenBald();
  // Ans Ende wie nach dem Maskieren: dort passen Reiter, Karte und Knoepfe ins Bild. Der Sprung
  // auf den Reiter lag 12 px hoeher, und die Seite huepfte bei jedem Wechsel.
  if (gestapelt()) springeZu(z.reiter === "vok" ? "bvok" : "b02", true);
}

document.addEventListener("uebertragung", () => laufAnzeigen(null));

/* --- Gestapelte Ansicht -------------------------------------------------
 *
 * Dieselben Grenzen wie im CSS, und dieselbe Einheit: `em` misst die
 * Schrift des BROWSERS, nicht `--skala`. Stuenden hier Pixel und dort `em`,
 * liefen Anzeige und Verhalten bei jedem Schriftwechsel auseinander.
 */
/* Die Grenze liegt seit 2.0 bei 81.24em (rund 1300 px): darunter stuenden
 * die drei Karten so schmal, dass das Vokabular seitlich rollte und 03
 * umbrach (Feedback des Anwenders, 18.10.2026). Vorher 59.99em. */
/* Offen nur untereinander und nicht quer auf dem Handy: unter 30em Hoehe
 * gehoert die ganze Karte 03 dem Promptfeld. */
/* Seit 3.0.0 auch nebeneinander offen. */
function vorschauVorgabe() {
  return !window.matchMedia("(max-height: 30em)").matches;
}

function gestapelt() {
  // Dieselbe Abfrage wie im CSS, Wort fuer Wort — Breite ODER Hoehe. Sonst
  // stuenden die Kaesten untereinander, aber es gaebe keinen Sprung zum
  // naechsten Schritt.
  return window.matchMedia(
    "(max-width: 81.24em), (max-height: 44em)").matches;
}

/* Ein Finger statt einer Maus (Handytest 20.11.2026). Dort oeffnet
 * jedes `focus()` auf einem Textfeld die Bildschirmtastatur: das Fenster wird
 * niedriger, der Browser rollt das Feld selbst ins Bild, und beides kaempfte
 * mit dem Sprung zum naechsten Schritt und schloss das Vorlagenmenue im
 * Augenblick, in dem es aufging. Wer tippt, soll die Tastatur selbst holen.
 */
function fingerBedienung() {
  return window.matchMedia("(pointer: coarse)").matches;
}

/* Fokus ohne Rollen, und mit dem Finger gar nicht. */
function fokusOhneSprung(feld) {
  if (!feld || fingerBedienung()) return;
  feld.focus({ preventScroll: true });
}

/* Zum naechsten Schritt springen — aber NUR, wenn die Kaesten
 * untereinander stehen. Nebeneinander sieht man den naechsten ohnehin.
 *
 * `prefers-reduced-motion` wird geachtet: wer Bewegung abgestellt hat,
 * bekommt denselben Sprung ohne Fahrt.
 */
/* Welcher Behaelter rollt gerade?
 * Das WANDERT. Dreispaltig rollt `main.raster`; gestapelt rollt die SEITE,
 * damit die Fusszeile im Fluss steht statt am Fensterrand zu kleben.
 * `scrollTop` auf einem Element, das nicht rollt, wirft nicht — es tut
 * nichts, deshalb muss hier der richtige stehen.
 */
function rollBehaelter() {
  // An `gestapelt()` gebunden und NICHT an gemessene Hoehen. Es ist dieselbe
  // Abfrage, die im CSS entscheidet, welcher Behaelter rollt. Ein
  // `scrollHeight > clientHeight` haette dasselbe MEISTENS ergeben und beim
  // leeren Fenster das Gegenteil.
  if (!gestapelt()) return $("raster");
  return document.scrollingElement || document.documentElement;
}

function wurzelVon() {
  return document.scrollingElement || document.documentElement;
}

function springeZu(kennung, unten = false) {
  // Wer springt, will die Kachel im Raster sehen: eine vergroesserte geht
  // zuerst zurueck an ihren Platz.
  if (z.gross && z.gross !== kennung) kachelGross(null);
  // Die Kachel muss in der gezeigten Ansicht stehen.
  ansichtFuer(kennung);
  if (!gestapelt()) return;
  // 02 und Vokabular: auf die Reiter darueber, sonst laege die Leiste unter
  // der Kopfzeile.
  const ziel = kennung === "b02" || kennung === "bvok" ? $("reiter02") : $(kennung);
  const rollen = rollBehaelter();
  if (!ziel || !rollen) return;

  // Wohin? Der Abstand des Ziels zum oberen Rand des Rollbehaelters, auf
  // dessen aktuellen Stand gerechnet. `scrollIntoView` waere kuerzer, aber
  // dann gehoert die Bewegung dem Browser.
  const ruhig = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (ruhig || typeof requestAnimationFrame !== "function") {
    if (unten) rollen.scrollTop = rollen === wurzelVon() ? seitenEnde(rollen) : rollen.scrollHeight;
    else ziel.scrollIntoView({ behavior: "auto", block: "start" });
    return;
  }

  const von = rollen.scrollTop;
  // Die Rollwurzel rechnet anders als ein rollendes Element.
  //
  // `document.scrollingElement.getBoundingClientRect().top` ist
  // **`-scrollTop`**: der Kasten der Wurzel beginnt am Dokumentanfang und
  // wandert beim Rollen mit hinauf. Ihn abzuziehen ADDIERTE den Rollstand
  // ein zweites Mal.
  //
  // Ein rollendes ELEMENT (`#raster`) verhaelt sich umgekehrt: sein Kasten
  // steht still, und sein `top` gehoert abgezogen.
  //
  // Tueckisch, weil der erste Sprung stimmt: die Seite steht noch oben, der
  // Rollstand ist 0 und der Fehler ebenso. Erst der zweite landet doppelt so
  // tief.
  const wurzel = document.scrollingElement || document.documentElement;
  const obenIm = rollen === wurzel ? 0
                                   : rollen.getBoundingClientRect().top;
  // Die Kopfzeile steht davor. Gestapelt ist sie `position: sticky` und
  // liegt ueber dem oberen Rand — ein Sprung auf Viewport-Null legte den
  // Kastentitel genau darunter.
  //
  // Gemessen, nicht als Zahl eingetragen: die Hoehe haengt an `--skala` und
  // am Umbruch der Kopfzeile. `position` wird mitgefragt: nebeneinander
  // steht die Kopfzeile im Fluss und verdeckt nichts.
  //
  // Darunter klebt die Schrittleiste und verdeckt ebenso — ohne sie lag der
  // Kachelkopf hinter ihr. Dazu ein Luftraum, damit
  // der obere Rand der Kachel samt Ecken sichtbar bleibt.
  const klebt = (el) => el && getComputedStyle(el).position === "sticky"
    ? el.getBoundingClientRect().height : 0;
  const kopf = $("kopfzeile");
  const leiste = $("schritte");
  const luft = klebt(leiste)
    ? parseFloat(getComputedStyle(document.documentElement).fontSize) * 0.75
    : 0;
  const verdeckt = klebt(kopf) + klebt(leiste) + luft;
  // `unten`: ganz ans Ende der Seite (nach dem Maskieren, Meldung
  // 18.12.2026), damit Karte, «In Prompt übernehmen» und «Neu» zu sehen sind.
  const roh = unten ? Math.max(0, rollen.scrollHeight - rollen.clientHeight)
    : von + ziel.getBoundingClientRect().top - obenIm - verdeckt;
  // Die Wurzel nie ueber `seitenEnde` hinaus (Firefox auf dem Handy).
  const nach = rollen === wurzel ? Math.min(roh, seitenEnde(wurzel)) : roh;
  if (Math.abs(nach - von) < 2) return;

  // Eigene Bewegung statt `behavior: "smooth"`. `smooth` tut in manchen
  // eingebauten Browsern gar nichts und ist in anderen zu schnell, um als
  // Bewegung sichtbar zu sein. Selbst gerechnet ist sie ueberall gleich:
  // schnell los, sanft aus (kubisch), rund vier Zehntel.
  const dauer = 420;
  const beginn = (window.performance || Date).now();
  const schritt = (jetzt) => {
    const t = Math.min(1, ((jetzt || (window.performance || Date).now())
                           - beginn) / dauer);
    const weich = 1 - Math.pow(1 - t, 3);
    rollen.scrollTop = von + (nach - von) * weich;
    if (t < 1) requestAnimationFrame(schritt);
  };
  requestAnimationFrame(schritt);
  // Absicherung (gemessen 21.10.2026): ein angefordertes Bild kam im
  // eingebauten Browser beim ersten Sprung nach dem Laden nie, und die Seite
  // blieb stehen. Nach der Bewegungszeit steht der Sprung auf jeden Fall am
  // Ziel; lief die Bewegung, aendert das nichts mehr.
  setTimeout(() => { rollen.scrollTop = nach; }, dauer + 120);
}

/* Die Sprachwahl hat zwei Gesichter: Knopfreihe und, bei wenig Breite,
 * ein Pulldown (seit 2.1, Feedback 20.10.2026). Beide zeigen dieselbe Wahl. */
function spracheMarkieren() {
  for (const k of document.querySelectorAll("[data-sprache]")) {
    k.classList.toggle("aktiv", k.dataset.sprache === z.sprache);
  }
  const wahl = $("sprachwahl");
  if (wahl) wahl.value = z.sprache;
}

async function spracheWaehlen(sprache) {
  if (!I18N[sprache]) return;
  z.sprache = sprache;
  spracheMarkieren();
  await ladeTags();
  zeichne();
  merkeSprache();
}

/* Das Vokabular steht seit 2.1 auch einspaltig immer offen: das Auf- und Zuklappen war ein Handgriff mehr, und zugeklappt
 * sah niemand, was maskiert ist. */

/* Die Beschriftung des Sendeknopfes: der Dienstname FETT, damit man sieht,
 * wohin es geht.
 *
 * Zusammengesetzt aus Knoten, nicht mit `innerHTML`. Der Dienstname kommt
 * aus den Einstellungen, also vom Server; ein eigener Dienst heisst, was
 * der Anwender tippt, und das darf kein Markup werden. `tests/test_app.py`
 * zaehlt die `innerHTML`-Stellen.
 */
/* Ein Knopf mit Zeichen UND Wort bekommt sein Wort als Tooltip, aber nur,
 * wenn das Wort nicht zu sehen ist: wird ein Fuss eng, blendet das CSS die
 * Beschriftung aus (`.kurz` oder eine Behaelterabfrage), und ohne Tooltip
 * waere der Knopf stumm. Steht das Wort da, sagte der Tooltip nur dasselbe
 * noch einmal. Dann auch
 * `aria-label`, weil ein ausgeblendetes Wort nicht vorgelesen wird.
 *
 * Eigene Titel werden nicht ueberschrieben: am Speichern-Knopf steht eine
 * Warnung ueber Vorlagen im Klartext. Deshalb die Marke `data-autotitel` —
 * was diese Funktion gesetzt hat, darf sie ueberschreiben, alles andere
 * nicht.
 */
function wortVersteckt(knopf) {
  if (knopf.classList && knopf.classList.contains("kurz")) return true;
  if (knopf.querySelector && knopf.querySelector(".kurztext")) {
    // Lange und kurze Beschriftung: der Tooltip, sobald die lange fehlt.
    const lang = knopf.querySelector(".langtext");
    const st = lang && getComputedStyle(lang);
    if (st && st.display === "none") return true;
  }
  for (const k of knopf.children || []) {
    if (String(k.tagName || "").toLowerCase() === "svg") continue;
    if (!String(k.textContent || "").trim()) continue;
    const st = getComputedStyle(k);
    if (st && st.display === "none") return true;
  }
  return false;
}

function knopfTitelSetzen() {
  for (const knopf of document.querySelectorAll("button")) {
    if (!knopf.querySelector || !knopf.querySelector("svg")) continue;
    // Traegt der Knopf eine lange und eine kurze Beschriftung, gilt die lange.
    const lang = knopf.querySelector(".langtext");
    const wort = String((lang && lang.textContent) || knopf.textContent || "").trim();
    if (!wort) continue;
    const eigen = knopf.getAttribute("title");
    if (eigen && knopf.getAttribute("data-autotitel") !== "1") continue;
    if (wortVersteckt(knopf)) {
      knopf.setAttribute("title", wort);
      knopf.setAttribute("aria-label", wort);
      knopf.setAttribute("data-autotitel", "1");
    } else if (knopf.getAttribute("data-autotitel") === "1") {
      knopf.removeAttribute("title");
      knopf.removeAttribute("aria-label");
      knopf.removeAttribute("data-autotitel");
    }
  }
}

function sendeBeschriftung() {
  const teile = t().sendenZu.split("{}");
  const ziel = $("senden-text");
  ziel.replaceChildren(
    document.createTextNode(teile[0] || ""),
    el("b", null, dienstJetzt().name),
    document.createTextNode(teile[1] || ""),
  );
}

/* «1.2 s» statt «1234 ms» — und ab einer Minute mit Minuten. */
function dauerWort(ms) {
  if (ms < 1000) return ms + " ms";
  if (ms < 60000) return (ms / 1000).toFixed(1).replace(".", ",") + " s";
  const m = Math.floor(ms / 60000);
  return m + " min " + Math.round((ms - m * 60000) / 1000) + " s";
}

export { ansichtWaehlen, fokusOhneSprung, gestapelt, kiSperreZeigen, knopfTitelSetzen,
        reiterWaehlen, reiterZeigen, rollBehaelter, schrittMitteMarkieren, sendeBeschriftung,
        spracheMarkieren, spracheWaehlen, springeZu, verlaufGefolgt, vorschauVorgabe, zeichne };
