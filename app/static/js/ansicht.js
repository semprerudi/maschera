/* MASCHERA, Oberflaeche: Schrittleiste, Zeichnen, Laufanzeige, Springen, Sprache, Maskieren, Ablage und Tastaturweg.
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`.
 */

"use strict";

import { I18N } from "./texte.js";
import { $, el, fehlerText, hinweisSchluessel, holeDokument, laufBeenden, leseHinweiseZeigen,
  entsperre, liesDatei, passwortFrage, maskiere, maskiereWord, meldungsZeile, neueKennung, restStellen, restWort, t, z } from "./grund.js";
import { protokoll } from "./meldung.js";
import { ausgehend, zeichneBeschriftung, zeichneFinal, zeichneHinaus, zeichneHinweise,
  zeichneMaskiert, zeichneVokabular } from "./kontext.js";
import { dienstJetzt, merkeSprache, zeichneVorlagen } from "./einstellungen.js";
import { ablagefachMoeglich, imEigenenFenster, zeichneBurger, zeichneDienstmenu,
  zeichneDokumentmenu } from "./menue.js";
import { abgleichOrig, ANLEITUNG_VERZUG, handlungSprung, hatWoerterbuch, kachelGross } from "./verbinde.js";
import { blobSichern, zeitstempel } from "./vokabular.js";
import { alsLesbaresBild, dateienHerunter } from "./dateien.js";
import { anleitungZeigen, fussEinpassenBald, ladeTags, markeGesetzt } from "./start.js";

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

/* --- Handlungen --------------------------------------------------------- */

/* --- Fortschritt --------------------------------------------------------
 *
 * Der Balken zeigt eine GEMESSENE Zahl. Nach dem Tokenisieren steht die
 * Zahl der Fenster fest, bevor gerechnet wird — der Server meldet sie unter
 * `/api/fortschritt`. Ein Balken, der eine Zahl erfindet, waere in diesem
 * Werkzeug besonders falsch.
 *
 * Solange nichts zu melden ist, wandert er, statt eine Laenge
 * vorzutaeuschen. Erst wenn `von` dasteht, wird er zu einer Strecke.
 */
/* --- Eigener Rollbalken der Seite ---------------------
 *
 * Gestapelt rollt die Seite UND jede Kachel (4/5 hoch, seit 2.5.1). Am rechten
 * Rand standen zwei schmale Balken fast aufeinander, und Maus wie Finger
 * erwischten den falschen. Der Balken des Browsers
 * laesst sich in Firefox weder verbreitern noch verschieben; deshalb zeichnet
 * MASCHERA ihn selbst, im eigenen Rand rechts der Kacheln:
 *  - eine breite Trefferflaeche, der Griff zum Ziehen, ein Klick auf die
 *    Schiene springt dorthin;
 *  - eine Marke je Kachel (01, 02, Vokabular, 03, 04, 05), ein Klick springt
 *    wie die Schrittleiste (`springeZu`), beim Ziehen steht daneben, wo man ist.
 * Rad, Tastatur und Wischen rollen die Seite wie bisher; die Schiene liest nur
 * den Stand. Sie ist `aria-hidden`: fuer Vorleser ist die Seite unveraendert.
 */
const SCHIENE_KACHELN = ["b01", "b02", "bvok", "b03", "b04", "b05"];

// Untereinander steht von 02 und Vokabular nur der offene Reiter da.
function schieneKacheln() {
  const zu = !gestapelt() ? null : z.reiter === "vok" ? "b02" : "bvok";
  // Nur sichtbare Kacheln: seit den zwei Ansichten sind die der anderen
  // ausgeblendet, und eine ausgeblendete hat oben 0. Beim Ziehen stand dann in
  // der Maskierung «Finaler Text».
  return SCHIENE_KACHELN.filter((id) => $(id) && id !== zu && $(id).offsetParent !== null);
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

/* Das Ende der Seite, wenn MASCHERA selbst rollt (Messung 19.12.2026 per USB
 * am Handy, Firefox auf Android). Ist die Leiste von Firefox eingeblendet,
 * meldet das Fenster 760 Punkte, ohne Leiste 864. Firefox rechnet das Ende
 * aber IMMER mit der grossen Hoehe. `scrollHeight - innerHeight` rollte darum
 * 104 Punkte zu weit, und Firefox zeigte sie oben als leere Flaeche ueber
 * Kopfzeile und Schrittleiste (`visualViewport.offsetTop` -103). Mit dem
 * Finger rechnet Firefox selbst und es stimmt. Die grosse Hoehe misst ein
 * unsichtbarer Kasten von `100lvh`; in anderen Browsern ist sie gleich dem
 * Fenster oder kleiner, und dann gilt das Fenster. */
function grosseHoehe() {
  let mass = $("lvh-mass");
  if (!mass && document.body) {
    mass = el("div", "lvh-mass");
    mass.id = "lvh-mass";
    mass.setAttribute("aria-hidden", "true");
    document.body.appendChild(mass);
  }
  return Math.max(window.innerHeight || 0, (mass && mass.offsetHeight) || 0);
}

function seitenEnde(wurzel) {
  return Math.max(0, wurzel.scrollHeight - grosseHoehe());
}

function schieneMass() {
  const wurzel = document.scrollingElement || document.documentElement;
  const bahn = $("rollschiene").clientHeight;
  const sicht = window.innerHeight;
  const hoch = wurzel.scrollHeight;
  const weg = Math.max(1, seitenEnde(wurzel));
  const griff = Math.max(40, Math.min(bahn, bahn * sicht / Math.max(hoch, 1)));
  return { wurzel, bahn, weg, griff, rollbar: hoch > sicht + 1 };
}

/* Wohin rollt die Seite, wenn die Kachel oben steht? Dieselbe Rechnung wie
 * `springeZu`: unter Kopfzeile und Schrittleiste, mit etwas Luft. */
function kachelZiel(id) {
  const k = $(id);
  if (!k) return 0;
  const w = document.scrollingElement || document.documentElement;
  const oben = (($("kopfzeile") || {}).offsetHeight || 0)
    + (($("schritte") || {}).offsetHeight || 0) + 8;
  return k.getBoundingClientRect().top + w.scrollTop - oben;
}

function kachelName(id) {
  const k = $(id);
  if (!k) return "";
  const nr = k.querySelector(".bereich-nr");
  const titel = k.querySelector(".bereich-titel");
  return ((nr ? nr.textContent + " " : "") + (titel ? titel.textContent : "")).trim();
}

function schieneZeichnen() {
  const schiene = $("rollschiene");
  if (!schiene) return;
  const an = gestapelt();
  if (an) document.documentElement.setAttribute("data-schiene", "1");
  else document.documentElement.removeAttribute("data-schiene");
  schiene.hidden = !an;
  if (!an) return;
  // Nur schreiben, wenn sich der Wert aendert: das lief
  // bei jedem Bild des Rollens und liess Firefox auf dem Handy jedesmal die
  // ganze Seite neu rechnen.
  const fuss = $("fusszeile");
  const fussH = ((fuss && fuss.offsetHeight) || 0) + "px";
  const wurzelStil = document.documentElement.style;
  if (wurzelStil.getPropertyValue("--fusshoehe") !== fussH) {
    wurzelStil.setProperty("--fusshoehe", fussH);
  }
  const m = schieneMass();
  const griff = $("rollgriff");
  schiene.classList.toggle("still", !m.rollbar);
  griff.style.height = m.griff + "px";
  const lauf = m.bahn - m.griff;
  griff.style.transform = "translateY("
    + Math.round(lauf * Math.min(1, m.wurzel.scrollTop / m.weg)) + "px)";
  // Die Marken an den Grenzen der Kacheln sind weg:
  // seit zwei Ansichten gibt es kaum noch Grenzen, die man ansteuern will.
}

/* Welche Kachel steht gerade oben? Fuer die Beschriftung beim Ziehen. */
function schieneWort() {
  const w = document.scrollingElement || document.documentElement;
  let jetzt = SCHIENE_KACHELN[0];
  for (const id of schieneKacheln()) {
    if (kachelZiel(id) <= w.scrollTop + window.innerHeight / 3) jetzt = id;
  }
  const wort = $("rollwort");
  wort.textContent = kachelName(jetzt);
  const g = $("rollgriff").getBoundingClientRect();
  const s = $("rollschiene").getBoundingClientRect();
  wort.style.top = Math.round(g.top - s.top + g.height / 2) + "px";
}

/* Die Vorschau in 03 folgt dem Wechsel zwischen untereinander und
 * nebeneinander: untereinander offen, nebeneinander zu.
 * Nur beim Wechsel; ein Klick dazwischen bleibt stehen. */
function vorschauFolgt() {
  const an = vorschauVorgabe();
  if (z.hinausAuf === an) return;
  z.hinausAuf = an;
  $("b03").classList.toggle("vorschau-zu", !an);
  $("hinaus-klappe").setAttribute("aria-expanded", String(an));
}

function schieneEinrichten() {
  const schiene = $("rollschiene");
  if (!schiene) return;
  let geplant = false;
  const bald = () => {
    if (geplant) return;
    geplant = true;
    requestAnimationFrame(() => {
      geplant = false;
      schieneZeichnen();
      if (schiene.classList.contains("zieht")) schieneWort();
    });
  };
  window.addEventListener("scroll", bald, { passive: true });
  window.addEventListener("resize", bald);
  if (window.visualViewport) {
    window.visualViewport.addEventListener("resize", bald);
    window.visualViewport.addEventListener("scroll", bald);
  }
  if (typeof ResizeObserver === "function") {
    new ResizeObserver(bald).observe(document.body);
  }
  // Ziehen am Griff: die Strecke des Griffs auf die Strecke der Seite.
  const griff = $("rollgriff");
  let start = null;
  griff.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    e.stopPropagation();
    // Das Mass gilt fuer den ganzen Zug: in Firefox auf
    // dem Handy blendet sich beim Rollen die Adressleiste aus und ein, die
    // Fensterhoehe aendert sich, und ein bei jeder Bewegung neu gerechnetes
    // Verhaeltnis liess die Seite flackernd auf und ab springen.
    // ⚠️ `screenY` und NICHT `clientY`: haelt
    // der Finger den Griff unten fest, blendet Firefox auf dem Handy die
    // Adressleiste ein und aus. Das Fenster verschiebt sich unter dem
    // ruhenden Finger, `clientY` aendert sich, der Griff rollt die Seite,
    // die Leiste geht wieder weg: die Seite sprang von selbst auf und ab,
    // Kopfzeile und Karten lagen uebereinander. Die Lage auf dem
    // Bildschirm bleibt stehen, solange der Finger steht.
    const m = schieneMass();
    start = { y: e.screenY, top: m.wurzel.scrollTop, weg: m.weg,
              lauf: Math.max(1, m.bahn - m.griff), wurzel: m.wurzel, zuletzt: -1 };
    griff.setPointerCapture(e.pointerId);
    schiene.classList.add("zieht");
    $("rollwort").hidden = false;
    schieneWort();
  });
  griff.addEventListener("pointermove", (e) => {
    if (!start) return;
    // Das Verhaeltnis bleibt fest, das Ende nicht:
    // blendet Firefox seine Leiste ein, waechst der Rollweg, und ein am
    // Anfang gemessenes Ende liess den Fuss unter der Leiste liegen.
    const roh = start.top + (e.screenY - start.y) * start.weg / start.lauf;
    const ende = schieneMass().weg;
    const ziel = Math.round(roh >= start.weg ? ende : Math.max(0, Math.min(ende, roh)));
    if (ziel === start.zuletzt) return;
    start.zuletzt = ziel;
    start.wurzel.scrollTop = ziel;
  });
  const los = () => {
    start = null;
    schiene.classList.remove("zieht");
    $("rollwort").hidden = true;
  };
  griff.addEventListener("pointerup", los);
  rolltestEinrichten(griff);
  griff.addEventListener("pointercancel", los);
  // Ein Klick auf die Schiene: der Griff springt mit seiner Mitte dorthin,
  // sofort wie beim Balken des Browsers (keine Glaettung, siehe `springeZu`).
  schiene.addEventListener("pointerdown", (e) => {
    if (e.target !== schiene && e.target !== schiene.firstElementChild) return;
    const m = schieneMass();
    const s = schiene.getBoundingClientRect();
    const anteil = (e.clientY - s.top - m.griff / 2) / Math.max(1, m.bahn - m.griff);
    m.wurzel.scrollTop = Math.max(0, Math.min(1, anteil)) * m.weg;
  });
  bald();
}

/* --- Messanzeige `?rolltest` (seit 19.12.2026) ----------------------------
 *
 * Fuer Fehler, die nur auf einem Geraet auftreten, das hier keiner hat
 * (Firefox auf dem Handy). Mit `?rolltest` in der Adresse
 * steht unten links eine kleine Tafel: Rollstand, Seiten- und Fensterhoehe,
 * die sichtbare Flaeche, die Lage der Kopfzeile und die letzten Ereignisse.
 * Ein Bildschirmfoto davon zeigt, was der Browser wirklich tut. Ohne den
 * Zusatz entsteht nichts. Nur `textContent`, nichts wird gesendet. */
function rolltestEinrichten(griff) {
  if (!/[?&]rolltest\b/.test(window.location.search || "")) return;
  const tafel = el("pre", "rolltest");
  document.body.append(tafel);
  const log = [];
  const w = () => document.scrollingElement || document.documentElement;
  const vv = window.visualViewport;
  const zeigen = () => {
    const k = $("kopfzeile").getBoundingClientRect();
    const oben = document.elementFromPoint(window.innerWidth / 2, 4);
    tafel.textContent = [
      "top " + Math.round(w().scrollTop) + " / max "
        + (w().scrollHeight - window.innerHeight),
      "seite " + w().scrollHeight + "  fenster " + window.innerHeight
        + "  icb " + document.documentElement.clientHeight,
      vv ? "sicht " + Math.round(vv.height) + " ab " + Math.round(vv.offsetTop)
        + "  gross " + grosseHoehe() : "sicht -",
      "kopf " + Math.round(k.top) + "  fuss " + Math.round($("fusszeile").getBoundingClientRect().bottom),
      "oben " + (oben ? oben.tagName.toLowerCase() + (oben.id ? "#" + oben.id : "")
        + (oben.classList.length ? "." + oben.classList[0] : "") : "-"),
      ...log,
    ].join("\n");
  };
  const merke = (was) => {
    log.unshift(was);
    if (log.length > 8) log.pop();
    zeigen();
  };
  window.addEventListener("scroll", zeigen, { passive: true });
  window.addEventListener("resize", () => merke("resize " + window.innerHeight));
  if (vv) {
    vv.addEventListener("resize", () => merke("sicht " + Math.round(vv.height)));
    vv.addEventListener("scroll", () => merke("sicht ab " + Math.round(vv.offsetTop)));
  }
  griff.addEventListener("pointermove", (e) =>
    merke("zug c" + Math.round(e.clientY) + " s" + Math.round(e.screenY)));
  zeigen();
}

/* --- Warten -----------------------------------------
 *
 * EIN kleiner Dialog fuer jede Wartezeit: Datei lesen (01), Maskieren (02),
 * maskierte Datei bauen (02). Vorher waren es drei Balken an drei Stellen. Gestapelt steht er mittig im Fenster; in drei
 * Spalten mittig in der Kachel, die arbeitet. Ein- und ausgeblendet wird im
 * CSS (`@starting-style`), damit `hidden` sofort stimmt.
 *
 * Er wartet nie endlos: «Abbrechen» und nach 15 Minuten die Zeitgrenze
 * brechen die Anfrage ab. Eine kaputte Datei liess ihn vorher stehen.
 */
const WARTEN_HOECHSTENS = 15 * 60 * 1000;
function warteAuf(kachel, text, art) {
  const w = $("warten");
  const ziel = gestapelt() ? document.body : ($(kachel) || document.body);
  if (w.parentNode !== ziel) {
    if (w.parentNode && w.parentNode.classList) w.parentNode.classList.remove("wartet");
    ziel.append(w);
  }
  w.classList.toggle("im-feld", ziel !== document.body);
  if (ziel !== document.body) ziel.classList.add("wartet");
  $("warten-text").textContent = text;
  $("warten-ab-text").textContent = t().wartenAb;
  w.classList.remove("meldet", "nachweis");
  $("warten-details").hidden = true;
  z.warteMeldung = null;
  z.warteStellen = null;
  z.warteArt = art || "";
  const lauf = $("lauf");
  lauf.hidden = false;
  lauf.classList.add("unbestimmt");
  lauf.title = "";
  $("lauf-fuellung").style.width = "";
  $("lauf-wort").textContent = "";
  $("lauf-schritt").textContent = "";
  z.warteSeit = (window.performance || Date).now();
  clearTimeout(z.warteUhr);
  const abbruch = new AbortController();
  z.warteAbbruch = abbruch;
  const kennung = neueKennung();
  z.laufKennung = kennung;
  abbruch.signal.addEventListener("abort", () => laufBeenden(kennung));
  z.warteGrund = null;
  z.warteUhr = setTimeout(() => {
    z.warteGrund = "zeit";
    abbruch.abort();
  }, WARTEN_HOECHSTENS);
  w.hidden = false;
  seiteSperren(w);
  return abbruch.signal;
}

/* Solange der Dialog steht, ist der Rest der Seite gesperrt.
 * `inert` auf allem neben dem Weg vom Dialog zur Seite: der Dialog selbst
 * bleibt bedienbar, auch wenn er in einer Karte sitzt. */
function seiteSperren(w) {
  seiteFrei();
  for (let k = w; k && k !== document.body && k.parentElement; k = k.parentElement) {
    for (const g of k.parentElement.children) {
      if (g === k || g.inert || g.tagName === "SCRIPT") continue;
      g.inert = true;
      g.classList.add("gesperrt");
      z.gesperrt.push(g);
    }
  }
}

function seiteFrei() {
  for (const g of z.gesperrt) { g.inert = false; g.classList.remove("gesperrt"); }
  z.gesperrt = [];
}

function warteZu() {
  clearTimeout(z.warteUhr);
  z.warteUhr = null;
  z.warteAbbruch = null;
  $("warten").hidden = true;
  seiteFrei();
}

/* Der Dialog bleibt stehen und meldet, was schiefging: eine Word-Datei, die die Nachlese zurueckhielt,
 * meldete sich in 01 unter der Ablage, und wer in 02 geklickt hatte, sah
 * «gar nichts». `satz` ist eine Funktion, wie bei `meldungsZeile`. */
function warteMeldet(satz, stellen) {
  const w = $("warten");
  z.warteMeldung = satz;
  z.warteStellen = stellen || null;
  w.classList.add("meldet");
  // Eine Warnung nach dem Herunterladen (die Datei ist da) liest sich als
  // Text, nicht als Fehler in Orange.
  w.classList.toggle("nachweis", !!stellen);
  $("lauf").hidden = true;
  $("warten-text").textContent = satz();
  $("warten-details").hidden = !stellen;
  $("warten-details").open = false;
  $("warten-details-titel").textContent = t().dokumentRestWo;
  $("warten-details-text").textContent = stellen ? stellen() : "";
  $("warten-ab-text").textContent = t().schliessen;
  w.hidden = false;
}

function warteAbbrechen() {
  if (z.warteMeldung) {
    z.warteMeldung = null;
    $("warten").classList.remove("meldet");
    warteZu();
    return;
  }
  if (!z.warteAbbruch) return;
  z.warteGrund = "hand";
  z.warteAbbruch.abort();
}

/* Ein Abbruch ist kein Serverfehler: er sagt, wer abgebrochen hat. */
function istAbbruch(e) {
  return !!e && e.name === "AbortError";
}
// Eine Funktion, kein Satz: die Zeile wechselt mit der Sprache.
function abbruchSatz() {
  const grund = z.warteGrund;
  return () => grund === "zeit" ? t().wartenZeit : t().wartenAbgebrochen;
}

function laufAnzeigen(stand) {
  // Ein Rennen: ist der Lauf in wenigen Millisekunden vorbei, kommt die
  // Antwort von `fortschrittHolen` NACH `laufAus` an und machte den Balken
  // wieder sichtbar — wandernd und ohne Ende. Die Wache steht HIER und nicht
  // nur an der Abfrage: so ist jede spaete Meldung wirkungslos, gleich woher
  // sie kommt.
  if (!z.laeuft) return;
  const kasten = $("lauf");
  const fuellung = $("lauf-fuellung");
  const wort = $("lauf-wort");
  const st = t();
  kasten.hidden = false;
  // Erst nach einem Augenblick: auf dem eigenen Geraet ist sie sofort drueben.
  const u = z.uebertragung;
  if (u && (window.performance || Date).now() - u.seit > 700) {
    kasten.classList.toggle("unbestimmt", u.anteil === null);
    fuellung.style.width = u.anteil === null ? "" : Math.round(u.anteil * 100) + "%";
    kasten.title = "";
    $("lauf-schritt").textContent = st.lSchritt[u.art];
    wort.textContent = u.anteil === null ? seitWort(st).replace(/^ · /, "")
      : Math.round(u.anteil * 100) + " %" + seitWort(st);
    return;
  }
  if (!stand || !stand.von) {
    kasten.classList.add("unbestimmt");
    fuellung.style.width = "";
    // Noch keine Zahl: die laufende Zeit zeigt, dass gearbeitet wird.
    wort.textContent = seitWort(st).replace(/^ · /, "");
    $("lauf-schritt").textContent = z.warteArt === "maskieren" ? st.lWartet : "";
    return;
  }
  kasten.classList.remove("unbestimmt");

  // Die letzten 8 % gehoeren dem Rest der Kette. Die Fenster decken NUR die
  // Modellerkennung ab — davor liegt das Zerlegen, danach Regeln,
  // Zusammenfuehren und Ersetzen. Ein Balken, der beim letzten Fenster voll
  // dasteht und dann noch eine Sekunde rechnet, haelt seine Zusage nicht.
  // Lieber 92 % und ehrlich.
  const MODELLTEIL = 0.92;
  const roh = Math.max(0, Math.min(1, stand.schritt / stand.von));
  // Seiten lesen und schwaerzen zaehlen ganz: dort
  // folgt nach der letzten Seite nichts Nennenswertes mehr.
  const anteil = stand.phase === "maskieren" ? 0.96
    : stand.phase === "modell" ? roh * MODELLTEIL : roh;
  fuellung.style.width = Math.round(anteil * 100) + "%";

  // «Fenster 9 von 12» ist ehrlich (der einzige Wert, den der Server vorher
  // exakt kennt), sagt dem Anwender aber nichts. Die Zahl bleibt als Tooltip;
  // sichtbar steht der Prozentsatz und, sobald er sich schaetzen laesst, die
  // Restzeit.
  kasten.title = stand.phase === "modell" ? st.lModell
    .replace("{}", stand.schritt).replace("{}", stand.von) : "";

  if (stand.phase === "maskieren") {
    wort.textContent = seitWort(st).replace(/^ · /, "");
    $("lauf-schritt").textContent = st.lMaskieren;
    return;
  }

  // Was gerade geschieht, bei einem PDF mit der Seite (seit 3.1.0).
  const schritt = st.lSchritt[stand.was] || "";
  $("lauf-schritt").textContent = schritt && stand.seiten > 1
    ? schritt + " · " + st.lSeite.replace("{}", stand.seite).replace("{}", stand.seiten)
    : schritt;
  wort.textContent = Math.round(anteil * 100) + " %"
    + (z.warteArt !== "dokument" && restTeil(stand, st) || seitWort(st));
}

/* Solange keine Restzeit feststeht: wie lange es schon dauert. Beim Erstellen
 * einer Datei immer: lesen, ersetzen und kontrollieren sind verschieden
 * schnell, und die Hochrechnung lag daneben (Meldung 22.12.2026). Die Zahl
 * zaehlt mit jeder Abfrage weiter, auch wenn der Balken an einer grossen
 * Stelle steht; so sieht man, dass nichts haengt. */
function seitWort(st) {
  const ms = (window.performance || Date).now() - (z.warteSeit || 0);
  return z.warteSeit && ms >= 3000 ? " · " + st.lSeit.replace("{}", restWort(ms)) : "";
}

/* Die Restzeit. Drei Regeln:
 *
 * 1. Hochgerechnet aus dem Durchschnitt seit Beginn der Messung, nicht aus
 *    dem letzten Schritt: ein langsames Fenster wirft sie nicht um.
 * 2. Erst nach 2 Sekunden und zwei Schritten; vorher steht nur der Prozentsatz.
 * 3. Sie waechst nie. Angezeigt wird das Kleinere aus der neuen Schaetzung
 *    und der alten, um die verstrichene Zeit heruntergezaehlt. Laeuft sie so
 *    unter eine Sekunde, waehrend noch gerechnet wird, faellt sie weg, statt
 *    stehen zu bleiben oder wieder zu steigen. */
const REST_AB_MS = 2000;

function restTeil(stand, st) {
  const jetzt = (window.performance || Date).now();
  if (!z.laufMessung || z.laufMessung.schritt > stand.schritt
      || z.laufMessung.von !== stand.von) {
    z.laufMessung = { zeit: jetzt, schritt: stand.schritt, von: stand.von,
                      gezeigt: null, gezeigtAm: 0, aus: false };
  }
  const m = z.laufMessung;
  const fenster = stand.schritt - m.schritt;
  const verstrichen = jetzt - m.zeit;
  if (m.aus || fenster < 2 || verstrichen < REST_AB_MS) return "";
  const schaetzung = verstrichen / fenster * Math.max(0, stand.von - stand.schritt);
  const rest = m.gezeigt === null ? schaetzung
    : Math.min(schaetzung, m.gezeigt - (jetzt - m.gezeigtAm));
  m.gezeigt = rest;
  m.gezeigtAm = jetzt;
  if (rest < 1000) {
    // Unter einer Sekunde bei laufender Arbeit: weg damit, fuer den Rest
    // dieses Laufs. Eine Zahl, die bei «1 s» stehen bleibt, ist falsch.
    m.aus = stand.schritt < stand.von;
    return "";
  }
  return " · " + st.lRest.replace("{}", restWort(rest));
}

function laufAus() {
  clearTimeout(z.fortschrittUhr);
  z.fortschrittUhr = null;
  z.laufMessung = null;
  z.laufKennung = "";
  $("lauf").hidden = true;
  $("lauf").classList.remove("unbestimmt");
  $("lauf-fuellung").style.width = "";
  warteZu();
}

/* Ein Zeitgeber, der sich SELBST neu stellt — kein `setInterval`. Ist der
 * Server beschaeftigt, staut ein Intervall die Anfragen auf, und die
 * Anzeige haengt der Rechnung hinterher, die sie beschreibt.
 */
async function fortschrittHolen() {
  if (!z.laeuft) return;
  // Unterwegs weiss der Server noch nichts, und die Frage bliebe im selben Netz haengen.
  if (z.uebertragung) {
    laufAnzeigen(null);
    z.fortschrittUhr = setTimeout(fortschrittHolen, 250);
    return;
  }
  try {
    const a = await fetch("/api/fortschritt?lauf=" + z.laufKennung);
    // Nach JEDEM `await` neu fragen, ob noch gelaufen wird. Zwischen dem
    // Absenden und der Antwort kann der Lauf zu Ende sein.
    if (a.ok && z.laeuft) laufAnzeigen(await a.json());
  } catch (e) { /* das Maskieren laeuft weiter; nur die Anzeige nicht */ }
  if (z.laeuft) z.fortschrittUhr = setTimeout(fortschrittHolen, 250);
}

document.addEventListener("uebertragung", () => laufAnzeigen(null));

/* Wie breit ist der Rollbalken auf DIESEM Geraet?
 *
 * Gemessen, nicht geraten: eine feste Zahl im CSS ist fuer einen schmalen
 * Balken zu gross und fuer einen breiten zu knapp, und dann kleben die
 * Feldknoepfe daran.
 *
 * Ein Probeklotz mit `overflow: scroll`: Aussenbreite minus Innenbreite.
 * Ueberlagernde Rollbalken geben 0 — dann bleibt der Abstand der blosse
 * Innenabstand, ohne Loch daneben.
 */
function messeRollbalken() {
  const probe = document.createElement("div");
  probe.style.position = "absolute";
  probe.style.top = "-9999px";
  probe.style.width = "100px";
  probe.style.height = "100px";
  probe.style.overflow = "scroll";
  document.body.appendChild(probe);
  const breite = probe.offsetWidth - probe.clientWidth;
  probe.remove();
  document.documentElement.style.setProperty(
    "--rollbalken", Math.max(0, breite) + "px");
  return breite;
}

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

function einspaltig() {
  return window.matchMedia("(max-width: 39.99em)").matches;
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

/* Tab folgt dem Arbeitsweg, nicht den Spalten. Im Quelltext steht 05 unter 01 in derselben Spalte, und Tab
 * sprang von 01 nach 05, bevor es 02 erreichte, mit einem Halt an jedem
 * kleinen Knopf dazwischen. Jetzt: nur Felder und Hauptknoepfe, in der
 * Reihenfolge der Schritte. Shift-Tab geht denselben Weg genau zurueck; ein
 * zweiter Weg rueckwaerts haette Stellen, von denen Tab vorwaerts nicht
 * weiss, wohin.
 *
 * Die Nebenknoepfe einer Kachel (Leeren, Kopieren, Herunterladen,
 * Vergroessern, Beispiel, Datei, Dienstmenue, Vokabular) erreicht man mit
 * den Pfeiltasten, sobald ein Knopf der Kachel den Fokus hat. 02 und das
 * Vokabular sind dabei eine Gruppe, das Vokabular hat keinen Hauptknopf.
 * Deaktivierte und unsichtbare Elemente fallen von selbst heraus. */
// Seit 3.0.0 in der Reihenfolge, in der man es
// sieht: oben «Neu» und die zwei Schritte, dann die Karten, und der untere
// «Neu» links vor «Kopieren», wie er dort steht.
const ARBEITSWEG = [
  "knopf-neu-oben", "ansicht-maske", "ansicht-ki",
  "orig", "knopf-maskieren",
  "reiter-text", "reiter-vok",
  "maskiert", "maskiert-feld", "knopf-uebernahme",
  "knopf-vorlagen", "prompt", "knopf-senden",
  "antwort04", "knopf-einpflegen04",
  "final", "knopf-neu-unten", "knopf-final-kopieren",
  "knopf-neu",
];
// Die Stelle einer Kachel auf dem Weg. «Neu» steht vor den Schritten (seit
// 25.11.2026), kommt im Weg aber weiter zuletzt: zuerst wird gearbeitet.
const WEGRANG = { b01: 1, b02: 2, bvok: 2, b03: 3, b04: 4, b05: 5 };
const WEGENDE = new Set(["knopf-neu"]);

function bedienbar(k) {
  return !!k && !k.disabled && !k.hidden && !(k.tabIndex < 0)
    && k.getClientRects().length > 0;
}

// Die Hauptknoepfe stehen seit 3.0.0 UNTER ihrer Karte, in einer
// eigenen Leiste ausserhalb von `.bereich`. Ohne diese Zuordnung hatten sie
// den Rang 0 und Tab sprang von einem Nebenknopf ueber sie hinweg.
const LEISTENRANG = { unter01: 1, weiterleiste: 2, unter03: 3, unter04: 4, unter05: 5 };
function wegRang(k) {
  if (WEGENDE.has(k.id)) return 6;
  const b = k.closest(".bereich");
  if (b) return WEGRANG[b.id] || 0;
  const l = k.closest("#unter01, #weiterleiste, #unter03, #unter04, #unter05");
  return (l && LEISTENRANG[l.id]) || 0;
}

// Liegt `a` auf dem Weg vor `b`? Erst die Kachel, darin der Quelltext.
function wegDavor(a, b) {
  const ra = wegRang(a), rb = wegRang(b);
  if (ra !== rb) return ra < rb;
  return !!(a.compareDocumentPosition(b) & 4);   // DOCUMENT_POSITION_FOLLOWING
}

// Das naechste (vor) bzw. vorherige Element auf dem Weg, oder null am Ende.
// Von einem Nebenknopf aus geht es dort weiter, wo er in seiner Kachel steht.
function wegSchritt(von, vor) {
  const weg = ARBEITSWEG.map($).filter(bedienbar);
  const i = weg.indexOf(von);
  if (i >= 0) return weg[i + (vor ? 1 : -1)] || null;
  if (vor) return weg.find((w) => wegDavor(von, w)) || null;
  return weg.filter((w) => wegDavor(w, von)).pop() || null;
}

// Was vor und nach dem Raster den Fokus nimmt: Kopfzeile und Fusszeile.
function randElemente(wo) {
  const wahl = wo === "kopf" ? "#kopfzeile button, #kopfzeile select"
                             : "footer a[href], footer button";
  return [...document.querySelectorAll(wahl)].filter(bedienbar);
}

// Ein offener Dialog haelt den Fokus: Tab laeuft darin im Kreis und nicht
// in die Seite dahinter (Gesamtanalyse 1.12.2026, G9; WCAG 2.1.2). Die
// Rueckfrage liegt ueber den Einstellungen, deshalb zuerst.
const DIALOGE = ["frage", "einst", "willkommen", "anleitung", "seite"];
function offenerDialog() {
  for (const id of DIALOGE) {
    const d = $(id);
    if (d && !d.hidden) return d;
  }
  return null;
}

function tabImDialog(e, dialog, ziel, vor) {
  const teile = Array.from(dialog.querySelectorAll(
    "button, a[href], input, select, textarea, [tabindex]")).filter(bedienbar);
  if (!teile.length) return;
  const i = teile.indexOf(ziel);
  let nach = null;
  if (i === -1) nach = vor ? teile[0] : teile[teile.length - 1];
  else if (vor && i === teile.length - 1) nach = teile[0];
  else if (!vor && i === 0) nach = teile[teile.length - 1];
  if (nach) { e.preventDefault(); nach.focus(); }
}

function tabWeg(e) {
  if (e.key !== "Tab" || e.ctrlKey || e.altKey || e.metaKey) return;
  // Wer mit der Tastatur geht, sieht den Fokus auch in den randlosen
  // Textfeldern (G9). Mit der Maus bleibt es beim Schreibstrich.
  document.documentElement.setAttribute("data-tastatur", "1");
  const ziel = e.target, vor = !e.shiftKey;
  if (!ziel || !ziel.closest) return;
  const dialog = offenerDialog();
  if (dialog) { tabImDialog(e, dialog, ziel, vor); return; }
  let nach = null;
  if ($("raster").contains(ziel) || ARBEITSWEG.includes(ziel.id)) {
    // In einem offenen Menue (Vorlagen, Dienste) gilt der Weg des Menues.
    if (ziel.closest(".vorlagen-menu, .dienstmenu")) return;
    nach = wegSchritt(ziel, vor);
    // Am Ende des Wegs hinaus, nicht zurueck in den Quelltext: sonst fiele
    // Tab nach «Neu» in Spalte 2. Die Fusszeile hat heute nichts
    // Bedienbares, dann geht es oben in der Kopfzeile weiter.
    if (!nach) {
      const kopf = randElemente("kopf"), fuss = randElemente("fuss");
      nach = vor ? (fuss[0] || kopf[0])
                 : (kopf[kopf.length - 1] || fuss[fuss.length - 1]);
    }
  } else {
    // Aus der Kopfzeile hinein und aus der Fusszeile zurueck: auf den Weg,
    // nicht auf den ersten Knopf im Quelltext.
    const kopf = randElemente("kopf"), fuss = randElemente("fuss");
    const weg = ARBEITSWEG.map($).filter(bedienbar);
    if (vor && ziel === kopf[kopf.length - 1]) nach = weg[0];
    else if (!vor && ziel === fuss[0]) nach = weg[weg.length - 1];
  }
  if (nach) { e.preventDefault(); nach.focus(); }
}

// Die Pfeilgruppe einer Kachel: alles Bedienbare ausser den Textfeldern.
function pfeilGruppe(k) {
  const b = k.closest(".bereich");
  if (!b) return [];
  const kacheln = b.id === "b02" || b.id === "bvok"
    ? [$("b02"), $("bvok")] : [b];
  return kacheln.flatMap((x) => [...x.querySelectorAll(
    "button, input[type=search], #ablage")]).filter(bedienbar);
}

function pfeilWeg(e) {
  if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
  if (e.ctrlKey || e.altKey || e.metaKey || e.shiftKey) return;
  const ziel = e.target;
  // Von Knoepfen aus. Im Suchfeld bewegen die Pfeile die Einfuegemarke und
  // springen erst am Rand des Textes weiter, in Textfeldern gar nicht.
  if (!ziel || !ziel.closest) return;
  if (ziel.tagName === "INPUT") {
    const rechts = e.key === "ArrowRight", l = ziel.value.length;
    if (ziel.selectionStart !== ziel.selectionEnd) return;
    if (rechts ? ziel.selectionEnd !== l : ziel.selectionStart !== 0) return;
  } else if (!(ziel.tagName === "BUTTON" || ziel.id === "ablage")) return;
  if (!$("raster").contains(ziel) || ziel.closest(".vorlagen-menu, .dienstmenu")) return;
  const gruppe = pfeilGruppe(ziel);
  const i = gruppe.indexOf(ziel);
  if (i < 0 || gruppe.length < 2) return;
  const n = gruppe.length;
  e.preventDefault();
  gruppe[(i + (e.key === "ArrowRight" ? 1 : -1) + n) % n].focus();
}

export { abbruchSatz, ablegen, ansichtWaehlen, dokumentHerunter, einspaltig, fokusOhneSprung,
  fortschrittHolen, gestapelt, istAbbruch, kiSperreZeigen, knopfTitelSetzen, laufAus, laufen,
  messeRollbalken, pfeilWeg, reiterWaehlen, reiterZeigen, rollBehaelter, schieneEinrichten,
  schrittMitteMarkieren, sendeBeschriftung, spracheMarkieren, spracheWaehlen, springeZu, tabWeg,
  verlaufGefolgt, vorschauFolgt, vorschauVorgabe, warteAbbrechen, warteAuf, warteMeldet, warteZu,
  zeichne };
