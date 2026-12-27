/* MASCHERA — Spalte 1 und 2.
 *
 * ⚠️ **Hier wird nichts erkannt.** Jede Maskierung kommt aus
 * `POST /api/anonymisieren`. Browserseitige Regexe als Notloesung waeren
 * genau der Fall, vor dem `specs/07_api.md` bei `ohne_modell`
 * warnt: eine Maskierung mit gruener Anzeige, die keine ist.
 * `tests/test_app.py` prueft das.
 *
 * ⚠️ **Nur `textContent`, nie `innerHTML` mit Serverdaten.** Der Text
 * stammt aus einem Dokument des Anwenders, also aus einer Quelle, die man
 * nicht kennt. Eine Oberflaeche, die sich das an einer Stelle angewoehnt,
 * tut es spaeter auch dort, wo es zaehlt.
 *
 * Farben, Quellenstriche und Tag-Plaketten stammen aus dem Entwurf.
 *
 * Die Teile unter `app/static/js/` sind Module ohne Buendler: jeder nennt
 * oben, was er von den anderen braucht, und unten, was er hergibt. Beim
 * Laden darf kein Teil einen anderen schon benutzen, nur in Funktionen:
 * sie beziehen sich im Kreis aufeinander. `start()` ruft allein `haupt.js`.
 */

"use strict";

import { I18N } from "./texte.js";
import { zeichenSinnbild } from "./sinnbilder.js";
import { THEMEN } from "./einstellungen.js";

/* --- Aus dem Entwurf uebernommen ---------------------------------------- */

const GROUP_PALETTE = {
  person:   ["var(--ph-gruppe-person-fl)", "var(--ph-gruppe-person-ra)", "var(--ph-gruppe-person-sc)"],
  origin:   ["var(--ph-gruppe-origin-fl)", "var(--ph-gruppe-origin-ra)", "var(--ph-gruppe-origin-sc)"],
  address:  ["var(--ph-gruppe-address-fl)", "var(--ph-gruppe-address-ra)", "var(--ph-gruppe-address-sc)"],
  contact:  ["var(--ph-gruppe-contact-fl)", "var(--ph-gruppe-contact-ra)", "var(--ph-gruppe-contact-sc)"],
  official: ["var(--ph-gruppe-official-fl)", "var(--ph-gruppe-official-ra)", "var(--ph-gruppe-official-sc)"],
  finance:  ["var(--ph-gruppe-finance-fl)", "var(--ph-gruppe-finance-ra)", "var(--ph-gruppe-finance-sc)"],
  health:   ["var(--ph-gruppe-health-fl)", "var(--ph-gruppe-health-ra)", "var(--ph-gruppe-health-sc)"],
  process:  ["var(--ph-gruppe-process-fl)", "var(--ph-gruppe-process-ra)", "var(--ph-gruppe-process-sc)"],
  plain:    ["var(--ph-gruppe-plain-fl)", "var(--ph-gruppe-plain-ra)", "var(--ph-gruppe-plain-sc)"]
};

/* Die Paletten mit eigenem Namen. WELCHES Tag welche traegt, sagt seit 2.8.0
 * der Pack (`farbe` je Tag in `/api/tags`, aus `oberflaeche.yaml`); vorher
 * stand hier eine Tabelle mit Schweizer Tagnamen (Gemini Ge4).
 */
const TYPE_COLORS = {
  fullname: ["var(--ph-tag-fullname-fl)", "var(--ph-tag-fullname-ra)", "var(--ph-tag-fullname-sc)"],
  city:     ["var(--ph-tag-city-fl)", "var(--ph-tag-city-ra)", "var(--ph-tag-city-sc)"],
  street:   ["var(--ph-tag-street-fl)", "var(--ph-tag-street-ra)", "var(--ph-tag-street-sc)"],
  date:     ["var(--ph-tag-date-fl)", "var(--ph-tag-date-ra)", "var(--ph-tag-date-sc)"],
  email:    ["var(--ph-tag-email-fl)", "var(--ph-tag-email-ra)", "var(--ph-tag-email-sc)"],
  phone:    ["var(--ph-tag-phone-fl)", "var(--ph-tag-phone-ra)", "var(--ph-tag-phone-sc)"],
  org:      ["var(--ph-tag-org-fl)", "var(--ph-tag-org-ra)", "var(--ph-tag-org-sc)"],
  case_id:  ["var(--ph-tag-case_id-fl)", "var(--ph-tag-case_id-ra)", "var(--ph-tag-case_id-sc)"],
  ahvn13:   ["var(--ph-tag-ahvn13-fl)", "var(--ph-tag-ahvn13-ra)", "var(--ph-tag-ahvn13-sc)"]
};
// Tag -> Name der Palette, gefuellt von `oberflaecheSetzen()`.
const FARBE_VON = {};

const TYPE_FALLBACK = [
  ["var(--ph-rest-1-fl)", "var(--ph-rest-1-ra)", "var(--ph-rest-1-sc)"],
  ["var(--ph-rest-2-fl)", "var(--ph-rest-2-ra)", "var(--ph-rest-2-sc)"],
  ["var(--ph-rest-3-fl)", "var(--ph-rest-3-ra)", "var(--ph-rest-3-sc)"],
  ["var(--ph-rest-4-fl)", "var(--ph-rest-4-ra)", "var(--ph-rest-4-sc)"]
];

/* **Der Rand sagt, wo Arbeit liegt — nicht, wo es sicher ist.**
 *
 * Die kraeftige Linie zieht den Blick dorthin, wo ein Mensch hinsehen muss.
 * Andersherum — kraeftig fuer «Pruefsumme, also sicher» — zeigte sie auf
 * die Stellen, an denen ohnehin nichts zu tun ist.
 *
 * `manuell` sticht hervor, obwohl dort nichts zu pruefen ist: wer als
 * Zweiter draufschaut, braucht genau diese Auskunft. Deshalb doppelt statt
 * einfach — es ist eine andere Aussage, nicht dieselbe in staerker.
 */
/* Die Farben stehen im Blatt, nicht hier. Was hier bleibt, ist die
 * STRICHART, und die ist eine Aussage und keine Farbe: ausgezogen, doppelt,
 * gestrichelt, gepunktet tragen im Dunkeln unveraendert.
 */
const SRC_STYLE = {
  // Seit 2.0 ohne sichtbaren Rand: die haeufigste Herkunft sieht aus wie im
  // Entwurf. Die anderen behalten ihren Rand als Hinweis.
  model:       "1px solid transparent",
  propagation: "1px solid transparent",
  manuell:     "3px double var(--manuell)",
  checksum:    "1px dashed var(--gr-matt)",
  regex:       "1px dashed var(--muster)",
  rule:        "1px dotted var(--color-neutral-500)"
};

/* Die haeufigsten zuoberst im Kontextmenue — sie decken den Grossteil der
 * Korrekturen ab, und niemand soll fuer «Nachname» durch 47 Eintraege
 * scrollen. Seit 2.8.0 vom Pack (`haeufig` in `/api/tags`), gefuellt von
 * `oberflaecheSetzen()`; dieselbe Liste bleibt dasselbe Objekt.
 */
const FREQUENT = [];

// `[a-z]*` wie `PLACEHOLDER_RE` in core/masking.py und specs/07: mit `?`
// wurde ein Vokabular mit `[FULLNAME_1aa]` ganz abgewiesen (Gegenpruefung
// 28.11.2026). Alle Platzhaltermuster dieser Datei folgen dem.
const PH_RE = /\[[A-Za-z][A-Za-z0-9_]*_\d+[a-z]*\]/g;

/* Wie `PH_RE`, aber duldet Markdown-Rueckstriche.
 *
 * Der Kopierknopf mancher KI-Dienste gibt MARKDOWN-QUELLTEXT heraus, und
 * dort werden `_` und `[` entwertet: `\[FULLNAME\_2\]`. `PH_RE` erkennt so
 * etwas nicht als Platzhalter — `nicht_gefunden` bliebe LEER, `ersetzt`
 * stuende auf 0, und die Oberflaeche meldete nichts, waehrend im fertigen
 * Text jede Maskierung stehen bliebe. Ein leerer Befund ist keine
 * Entwarnung.
 */
const PH_ROH = /\\?\[([A-Za-z][A-Za-z0-9_\\]*?)\\?_(\d+)([a-z]*)\\?\]/g;

/* Markdown-Entwertung in Platzhaltern zuruecknehmen.
 *
 * NUR INNERHALB VON PLATZHALTERN. Ein globales `\\(.)` -> `$1` waere das
 * Naheliegende und das Falsche: KI-Antworten tragen Pfade wie `C:\Users\…`,
 * LaTeX wie `\alpha` und Code, in denen der Rueckstrich etwas bedeutet.
 * Angefasst wird nur, was die FORM eines Platzhalters hat.
 *
 * Das ist DEKODIEREN, nicht raten: `\_` ist derselbe Platzhalter in einer
 * Transportform. Anders bei der Gross-/Kleinschreibung, fuer die
 * `app/serve.py` bewusst nichts repariert — dort waere es ein anderer
 * Platzhalter, hier derselbe.
 *
 * Gibt Text und Anzahl zurueck, damit der Aufrufer es MELDEN kann.
 */
function markdownZurueck(text) {
  let anzahl = 0;
  const sauber = String(text || "").replace(
    PH_ROH, (ganz, name, nr, endung) => {
      const neu = "[" + name.replace(/\\/g, "") + "_" + nr + endung + "]";
      if (neu !== ganz) anzahl++;
      return neu;
    });
  return { text: sauber, anzahl };
}

/* Zerschlagene Platzhalter ergaenzen — aber NUR, was das Woerterbuch
 * bestaetigt.
 *
 * Manche KI-Antworten enthalten Reste wie
 *
 *     GIVENNAME_2]\[FULLNAME_2]GIVENNAME\_2] \[FULLNAME\_2]
 *
 * — die Haelfte ohne oeffnende Klammer. `markdownZurueck()` fasst das zu
 * Recht nicht an.
 *
 * **Das Woerterbuch ist der Beweis, nicht die Vermutung.** Ergaenzt wird
 * eine Klammer nur, wenn `[NAME_N]` in diesem Lauf WIRKLICH vergeben wurde
 * — ein Abgleich mit dem, was das Werkzeug selbst eingesetzt hat, kein
 * Raten ueber den Text. Deshalb etwas anderes als die
 * Gross-/Kleinschreibung, fuer die `app/serve.py` nichts repariert: dort
 * waere `[name_1]` ein Platzhalter, den es nie gab. Hier gab es ihn.
 *
 * Was das Woerterbuch NICHT kennt, bleibt stehen und wird GEMELDET.
 */
// Auch Platzhalter eigener Regeln mit Kleinbuchstaben (`Dossier_1]`), und
// mehrteilige mit Markdown-Rueckstrichen im Namen (`PLACE\_OF\_ORIGIN\_1]`),
// die vorher trotz Woerterbucheintrag stehen blieben (Gegenpruefung 28.11.2026).
const PH_BRUCH = /(^|[^[\\])\\?([A-Za-z][A-Za-z0-9_\\]*?)\\?_(\d+)([a-z]*)\]/g;

function zerschlageneErgaenzen(text, woerterbuch) {
  const wb = woerterbuch || {};
  const ergaenzt = [];
  const sauber = String(text || "").replace(
    PH_BRUCH, (ganz, davor, name, nr, endung) => {
      const ph = "[" + name.replace(/\\/g, "") + "_" + nr + endung + "]";
      if (!(ph in wb)) return ganz;      // unbekannt -> unangetastet
      if (!ergaenzt.includes(ph)) ergaenzt.push(ph);
      return davor + ph;
    });
  return { text: sauber, ergaenzt };
}

/* Steht noch etwas Platzhalteraehnliches im Text, das KEIN gueltiger
 * Platzhalter ist? Gibt die Fundstellen zurueck.
 *
 * Repariert wird hier NICHTS — ein `NAME_2]` ohne oeffnende Klammer koennte
 * gewoehnlicher Text sein, und wer das erriete, schriebe einen echten Wert
 * in einen Brief, den niemand geprueft hat.
 */
// Ein halber Platzhalter: mit oeffnender Klammer und ohne schliessende, oder
// umgekehrt. Die ganzen sind vorher ausgeblendet.
const PH_REST = /\\?\[[A-Za-z][A-Za-z0-9_\\]*?\\?_\d+(?!\d)[a-z]*(?![a-z])(?!\\?\])|(?<![[\\A-Za-z0-9_])[A-Za-z][A-Za-z0-9_\\]*?\\?_\d+(?!\d)[a-z]*\\?\]/g;

function entwerteteReste(text) {
  // Vorher suchte diese Funktion mit `PH_ROH`, nachdem `markdownZurueck()`
  // jeden Treffer von `PH_ROH` schon in einen gueltigen Platzhalter
  // verwandelt hatte: sie fand strukturell nie etwas, und `\[FULLNAME\_1`
  // blieb ungemeldet (Gegenpruefung 28.11.2026). Jetzt: gueltige
  // Platzhalter ausblenden, entwertete ganze melden (wie bisher), dann nach
  // halben suchen.
  const roh = String(text || "");
  const gut = new Set(roh.match(PH_RE) || []);
  const reste = [];
  PH_ROH.lastIndex = 0;
  let m;
  while ((m = PH_ROH.exec(roh)) !== null) {
    if (!gut.has(m[0]) && !reste.includes(m[0])) reste.push(m[0]);
  }
  const s = roh.replace(PH_ROH, (x) => " ".repeat(x.length));
  PH_REST.lastIndex = 0;
  while ((m = PH_REST.exec(s)) !== null) {
    if (!reste.includes(m[0])) reste.push(m[0]);
  }
  return reste;
}

/* Die vorgegebenen Dienste. Die Einstellungen koennen sie aendern. */
const DIENSTE = [
  { id: "chatgpt", name: "ChatGPT", url: "https://chatgpt.com/" },
  { id: "claude",  name: "Claude",  url: "https://claude.ai/new" },
  { id: "copilot", name: "Copilot", url: "https://copilot.microsoft.com/" },
  { id: "gemini",  name: "Gemini",  url: "https://gemini.google.com/app" },
  { id: "mistral", name: "Mistral", url: "https://chat.mistral.ai/chat" },
];

/* Die Gruppen der Tags kommen seit 2.7.0 vom Pack (`gruppen` in
 * taxonomy.yaml, ueber `/api/tags`). Vorher stand hier die Tabelle mit
 * Schweizer Tagnamen; ein zweiter Pack haette die Oberflaeche aendern
 * muessen. Gestaltung bleibt hier: die Farben je Gruppe (`farbe()`) und die
 * Gruppennamen in `texte_*.js`.
 *
 * `ladeTags()` fuellt beide Tabellen; die Reihenfolge der Schluessel ist die
 * des Packs und damit die von Kontextmenue, Filter und Einstellungen.
 * Vollstaendigkeit prueft der Pack (`validate()`), die Uebernahme
 * `tests/test_oberflaeche.js` Punkt 26.
 */
/* Haeufige Tags und eigene Farben vom Pack (seit 2.8.0). Fehlt beides, hat
 * das Menue keine Rubrik «Haeufig» und jedes Tag die Farbe seiner Gruppe:
 * sichtbar schlichter, nicht falsch.
 */
function oberflaecheSetzen(d) {
  FREQUENT.length = 0;
  for (const k of Object.keys(FARBE_VON)) delete FARBE_VON[k];
  for (const tag of ((d && Array.isArray(d.haeufig)) ? d.haeufig : [])) {
    if (typeof tag === "string") FREQUENT.push(tag);
  }
  for (const e of ((d && Array.isArray(d.tags)) ? d.tags : [])) {
    if (e && typeof e.tag === "string" && typeof e.farbe === "string") {
      FARBE_VON[e.tag] = e.farbe;
    }
  }
}

const TAG_GRUPPEN = {};
const GRUPPE_VON = {};
function gruppenSetzen(liste) {
  for (const k of Object.keys(TAG_GRUPPEN)) delete TAG_GRUPPEN[k];
  for (const k of Object.keys(GRUPPE_VON)) delete GRUPPE_VON[k];
  for (const e of (liste || [])) {
    if (!e || typeof e.gruppe !== "string" || !Array.isArray(e.tags)) continue;
    TAG_GRUPPEN[e.gruppe] = e.tags.slice();
    for (const tag of e.tags) GRUPPE_VON[tag] = e.gruppe;
  }
}

/* Vier Sprachen: in einer franzoesischen Oberflaeche soll der Knopf, der
 * etwas vorfuehrt, keinen deutschen Text vorfuehren.
 */
const BEISPIEL = {
  de: "Sehr geehrte Damen und Herren\n\n"
    + "am 14.03.2026 hat Frau Andrea Brülhart, wohnhaft an der Lindenstrasse "
    + "12, 3011 Bern, bei uns eine Beschwerde zum Dossier ZH-2026/4471 "
    + "eingereicht. Sie erreichen sie unter andrea.bruelhart@example.ch oder "
    + "+41 79 412 55 08.\n\nDie Maschera Immobilien AG hat bestätigt, dass "
    + "Frau Brülhart die Miete seit Januar fristgerecht bezahlt. Ihre "
    + "Versichertennummer lautet 756.1234.5678.97.\n\n"
    + "Wir bitten um eine Rückmeldung bis am 30.04.2026.\n\n"
    + "Freundliche Grüsse\nMartin Kessler",
  fr: "Madame, Monsieur\n\n"
    + "le 14.03.2026, Madame Andrea Brülhart, domiciliée Lindenstrasse 12, "
    + "3011 Berne, a déposé une réclamation concernant le dossier "
    + "ZH-2026/4471. Vous pouvez la joindre à andrea.bruelhart@example.ch ou "
    + "au +41 79 412 55 08.\n\nMaschera Immobilien AG a confirmé que Madame "
    + "Brülhart paie son loyer dans les délais depuis janvier. Son numéro "
    + "d'assuré est 756.1234.5678.97.\n\n"
    + "Nous vous prions de nous répondre jusqu'au 30.04.2026.\n\n"
    + "Avec nos meilleures salutations\nMartin Kessler",
  it: "Gentili signore, egregi signori\n\n"
    + "il 14.03.2026 la signora Andrea Brülhart, domiciliata in "
    + "Lindenstrasse 12, 3011 Berna, ha presentato un reclamo relativo al "
    + "dossier ZH-2026/4471. È raggiungibile all'indirizzo "
    + "andrea.bruelhart@example.ch o al numero +41 79 412 55 08.\n\n"
    + "La Maschera Immobilien AG ha confermato che la signora Brülhart paga "
    + "la pigione puntualmente da gennaio. Il suo numero d'assicurato è "
    + "756.1234.5678.97.\n\n"
    + "Vi preghiamo di rispondere entro il 30.04.2026.\n\n"
    + "Cordiali saluti\nMartin Kessler",
  en: "Dear Sir or Madam\n\n"
    + "On 14.03.2026, Ms Andrea Brülhart, residing at Lindenstrasse 12, "
    + "3011 Bern, filed a complaint regarding case ZH-2026/4471. She can be "
    + "reached at andrea.bruelhart@example.ch or +41 79 412 55 08.\n\n"
    + "Maschera Immobilien AG has confirmed that Ms Brülhart has paid her "
    + "rent on time since January. Her insurance number is "
    + "756.1234.5678.97.\n\n"
    + "We kindly ask for a reply by 30.04.2026.\n\n"
    + "Kind regards\nMartin Kessler",
};

/* --- Zustand ------------------------------------------------------------ */

const z = {
  sprache: "de",
  // Filter im Vokabular (seit 2.0): «alle» oder eine Gruppe aus TAG_GRUPPEN.
  vokFilter: "alle",
  // Offener Reiter in 02, untereinander: «text» | «vok».
  reiter: "text",
  ansicht: "maske",       // «maske» oder «ki», seit 3.0.0
  bearbeiten: false,
  tray: true,
  fenstermodus: "widget",
  // Schnittstelle fuer andere Programme (seit 2.10.0, S11), aus
  // `/api/einstellungen`. Der Schluessel selbst steht nie in `z`.
  schnittstelleAn: false,
  // «automatisch» und nicht «hell»: die Vorgabe UEBERLAESST die Wahl dem
  // System.
  thema: "automatisch",
  // Was in Bereich 05 zuletzt stand — damit `zeichneFinal` eine
  // Bearbeitung des Anwenders nicht ueberschreibt.
  finalBearbeitet: null,
  // Die Eintraege des Burgermenues, aus `adressen.json`.
  adressen: [],
  burgerOffen: false,
  zustand: null,          // /api/zustand
  diensteFest: false,     // Dienste von der IT vorgegeben (seit 2.9.0)
  tags: {},               // tag -> {bezeichnung, gruppe, bspd, …}
  orig: "",
  // Die abgelegte Word-Datei und der Text, den sie beim Einlesen ergab
  // (seit 3.0.0). Nur solange 01 genau diesen Text zeigt, wird die Datei
  // direkt maskiert; wer den Text aendert, maskiert den Text.
  datei: null,
  // Mehrere auf einmal (seit 3.5.0): 01 zeigt sie als einen Text, zurueck
  // kommen sie einzeln maskiert in einem ZIP.
  dateien: [],
  dateiText: "",
  antwort: null,          // /api/anonymisieren
  laeuft: false,
  sendeUhr: null,
  // Haelt den Ziehschleier, solange `dragover` nachkommt.
  ziehUhr: null,
  ablageGrossUhr: null,
  // Marken «schon gesehen» aus den Einstellungen; gelesen nur im eigenen
  // Fenster (siehe `markeGesetzt`).
  marken: [],
  // Mit oder ohne Tags in der heruntergeladenen Datei (seit 3.0.0); gemerkt
  // wie die Marken (`tagsMerken`).
  dokumentTags: true,
  // Der Ladedialog: Abbruch, Grund, Zeitgrenze.
  warteAbbruch: null,
  warteGrund: null,
  warteUhr: null,
  warteArt: "",
  warteMeldung: null,
  // Die Stellen zur Warnung nach dem Herunterladen, zum Aufklappen.
  warteStellen: null,
  // Was der Wartedialog gesperrt hat (`inert`), zum Freigeben.
  gesperrt: [],
  willkommenSeite: 0,
  willkommenKurz: false,
  laufKennung: "",
  // Eine grosse Datei ist unterwegs: { art: "hoch" | "runter", anteil, seit }.
  uebertragung: null,
  // Was «Rückgängig» nach dem Entfernen einer Maske wiederherstellt.
  entfernt: null,
  anleitungSeite: 0,
  anleitungFaellig: false,
  beispielGeprueft: false,
  // Holt den Stand, solange maskiert wird.
  fortschrittUhr: null,
  // Erst ein Klick auf «Uebernahme in Prompt» traegt den maskierten Text in
  // die dritte Spalte. Vorher steht dort NICHTS von diesem Dokument: die
  // Spalte, die hinausgeht, fuellt sich nicht von selbst.
  uebernommen: false,
  prompt: "",
  antwort04: "",
  final: null,
  // Das Ergebnis, dessen Banner «Platzhalter blieben stehen» geschlossen ist.
  offenZu: null,
  dienst: "claude",
  kontext: null,
  // Offene Gruppen im Kontextmenue, jede von Hand auf- und zugeklappt
  // (seit 2.1); «Häufig» steht zu Beginn offen. Gilt fuer die Sitzung.
  kontextOffen: new Set(["zuletzt", "haeufig"]),
  kontextSuche: "",      // Suchwort im Kontextmenue, gilt bis zum Schliessen
  gross: null,           // Kennung der vergroesserten Kachel, sonst null
  hinweiseAuf: false,    // ruhige Hinweise unter dem Kopf von 02 offen
  hinausAuf: false,      // «Prompt & maskierter Text» in 03 aufgeklappt
  uebernahmeLaeuft: false, // Dreher im Balken, kurz nach «Übernahme in Prompt»
  dienste: DIENSTE.map((d) => ({ ...d })),
  eigenesFenster: true,
  schriftgroesse: 100,
  schriftart: "werk",
  klartext: [],
  bspdTags: [],
  regelnYaml: "",
  regelnAn: false,        // eigene Regeln eingeschaltet (seit 2.10.0)
  vokMeldung: null,
  // Die Meldung des Einstellungsdialogs — ein eigener Kanal, siehe meldeVok().
  einstMeldung: "",
  vorlagen: [],
  vorlage: null,          // Name der gewaehlten Vorlage
  vorlagenOffen: false,
  vorlagenFilter: "",
  vokSuche: "",           // Suchwort im Vokabular (seit 2.1)
};

function t() { return I18N[z.sprache] || I18N.de; }

// Ein Hinweis des Servers in der gewaehlten Sprache.
//
// Der Server schickt `{schluessel, werte, text}`; der Satz steht in
// `TEXTE[sprache].hinweise`. `text` ist die deutsche Rueckfallfassung fuer
// einen Schluessel, den diese Oberflaeche nicht kennt — besser ein deutscher
// Satz als keiner. Eine blosse Zeichenkette wird ebenfalls angezeigt.
//
// Ein Wert, der ein Feld ist, gilt als LISTE VON SCHLUESSELN und wird selbst
// uebersetzt — so bleiben auch «Kopfzeilen, Fusszeilen» in der Meldung
// `nicht_gelesen` in der richtigen Sprache.
function hinweisText(h) {
  if (typeof h === "string") return h;
  if (!h || typeof h !== "object") return "";
  const tab = t().hinweise || {};
  let satz = tab[h.schluessel];
  if (!satz) return h.text || "";
  for (const [name, wert] of Object.entries(h.werte || {})) {
    const gesetzt = Array.isArray(wert)
      ? wert.map((k) => tab[k] || k).join(", ")
      : String(wert);
    satz = satz.split("{" + name + "}").join(gesetzt);
  }
  return satz;
}

// Der Schluessel, wo einer da ist — fuer Vergleiche, die nicht am
// Wortlaut haengen sollen.
function hinweisSchluessel(h) {
  return (h && typeof h === "object") ? h.schluessel : null;
}

// Eine Meldung des Servers — Fehler oder Warnung — in der gewaehlten
// Sprache. Dieselbe Bauart wie `hinweisText`.
//
// `text` bleibt der Rueckfall: kennt die Oberflaeche den Schluessel nicht —
// ein neuerer Server, eine aeltere Oberflaeche —, steht der deutsche Satz
// da und nicht eine leere Zeile.
function meldungText(text, schluessel, werte) {
  const satz = (t().meldungen || {})[schluessel];
  if (!satz) return String(text == null ? "" : text);
  let fertig = satz;
  for (const [name, wert] of Object.entries(werte || {})) {
    fertig = fertig.split("{" + name + "}").join(String(wert));
  }
  // Eine Klammer, deren Wert der Server nicht mitschickt, faellt weg (seit
  // 3.0.0): «(FULLNAME_3, word/settings.xml)» steht nur, wo die
  // Nachlese den Ort kennt.
  return fertig.replace(/\s*\([^()]*\{[a-z_]+\}[^()]*\)/g, "");
}

// Der Warnungsteil einer Antwort, uebersetzt. Fehlt die Warnung, kommt
// der leere Text zurueck — die Befundzeile wird dann geleert, nicht mit
// «undefined» gefuellt.
function warnungText(d) {
  if (!d || !d.warnung) return "";
  return meldungText(d.warnung, d.warnung_schluessel, d.warnung_werte);
}

// Ein `Error` aus einer Serverantwort, mit Schluessel und Werten am
// Objekt. `fehlerText(e)` macht daraus den Satz in der Sprache der
// Oberflaeche.
//
// Die Sprache wird ERST BEIM ANZEIGEN gewaehlt, nicht beim Fangen. Sonst
// stuende ein Fehler, der vor einem Sprachwechsel entstand, danach in der
// alten Sprache da.
function serverFehler(d, status) {
  const e = new Error(d.fehler || ("HTTP " + status));
  e.schluessel = d.fehler_schluessel;
  e.werte = d.fehler_werte;
  e.status = status;
  return e;
}

// ⚠️ NIE DEN ROHEN TEXT DES BROWSERS. Kommt eine Anfrage gar nicht an,
// wirft `fetch` einen `TypeError`, dessen Text der Browser setzt —
// «Failed to fetch» in Edge und Chromium, «NetworkError …» in Firefox,
// immer englisch. Er stand so in einer italienischen Oberflaeche.
// `tests/test_oberflaeche.js` Punkt 78 haelt beide Wege fest.
function fehlerText(e) {
  if (!e) return "";
  if (e.schluessel) return meldungText(e.message, e.schluessel, e.werte);
  if (e instanceof TypeError) return t().verbindungWeg;
  if (e.status) return t().httpFehler.replace("{status}", String(e.status));
  return String(e.message || e);
}

function typOf(tag) {
  return String(tag || "").replace(/^\[|\]$/g, "").replace(/_\d+[a-z]*$/, "");
}

function farbe(typ) {
  const eigen = FARBE_VON[typ];
  if (eigen && TYPE_COLORS[eigen]) return TYPE_COLORS[eigen];
  // Die Palette des Entwurfs traegt englische Gruppennamen, die Zuordnung
  // hier deutsche. Eine Uebersetzung, damit beide bleiben duerfen.
  const englisch = { person: "person", herkunft: "origin",
                     anschrift: "address", erreichbar: "contact",
                     amtlich: "official", finanzen: "finance",
                     gesundheit: "health", verfahren: "process" };
  const g = englisch[GRUPPE_VON[typ]];
  if (g && GROUP_PALETTE[g]) return GROUP_PALETTE[g];
  let n = 0;
  for (let i = 0; i < typ.length; i++) n = (n * 31 + typ.charCodeAt(i)) % 997;
  return TYPE_FALLBACK[n % TYPE_FALLBACK.length];
}

/* Das Thema ans Wurzelelement — oder eben NICHT.
 *
 * «automatisch» entfernt das Attribut, statt eines zu setzen. Nur ohne
 * Attribut greift `@media (prefers-color-scheme: dark)`; ein
 * `data-thema="automatisch"` waere ein dritter Zustand, den das Blatt nicht
 * kennt.
 */
/* Die Adresse der Maske zur Farbwahl. Ein BILD sieht `data-thema` der Seite
 * nicht; die Wahl reist deshalb in der Adresse, und `maske.svg` faerbt per
 * `:target` um. «automatisch» braucht keine: dort entscheidet in der Datei
 * `prefers-color-scheme`. */
function maskeAdresse() {
  return z.thema === "hell" || z.thema === "dunkel"
    ? "maske.svg#" + z.thema : "maske.svg";
}

function themaAnwenden() {
  // Die Reihe zeigt, welche Stufe gilt — sonst waeren es drei Knoepfe, von
  // denen keiner sagt, wo man steht.
  for (const stufe of THEMEN) {
    const k = $("thema-" + stufe);
    if (!k) continue;
    k.classList.toggle("aktiv", z.thema === stufe);
    k.setAttribute("aria-checked", String(z.thema === stufe));
  }
  const w = document.documentElement;
  if (z.thema === "hell" || z.thema === "dunkel") {
    w.setAttribute("data-thema", z.thema);
  } else {
    w.removeAttribute("data-thema");
  }
  // Startbildschirm und Kopf der Einseiter zeigen die Maske als `<img>`;
  // die Kopfzeile als Hintergrund, und den stellt das Blatt um.
  for (const b of document.querySelectorAll("img.maske")) b.src = maskeAdresse();
}

function $(id) { return document.getElementById(id); }

/* --- Rueckfragen ---------------------------------------------------------
 *
 * ⚠️ KEIN `window.confirm`, KEIN `window.prompt`. Die Rueckfrage des
 * Browsers traegt einen Titel, den die Seite nicht setzen kann
 * («127.0.0.1:4141 says»), Knoepfe in der Sprache des Browsers statt der
 * Oberflaeche («OK / Cancel» unter einer italienischen Frage) und eine
 * feste Breite, die im schmalen Fenster ueber den Rand ragt.
 * `tests/test_oberflaeche.js` Punkt 79 verbietet beide.
 *
 * `frage()` gibt ein Versprechen auf ja/nein, `eingabe()` eines auf den
 * Text oder null. Beide gehen ueber `frageWeg`, damit die Pruefung
 * antworten kann, ohne einen Knopf zu druecken — den Dialog selbst prueft
 * sie getrennt.
 */
let frageOffen = null;
// Schon im eigenen Dialog bestaetigt — dann nicht nochmals im Browser.
let neuladenErlaubt = false;
function neuladenErlauben() { neuladenErlaubt = true; }

function frageZeigen(text, opt) {
  const o = opt || {};
  const s = t();
  const mitEingabe = typeof o.vorschlag === "string";
  // Eine noch offene Frage gilt als abgelehnt. Zwei Versprechen auf einen
  // Dialog liessen das erste fuer immer haengen.
  if (frageOffen) frageSchliessen(false);
  // Fett ist die Frage, nicht die erste Bildschirmzeile: auf dem Handy hoerte das Fett sonst
  // mitten im Satz auf (bis 24.12.2026 `::first-line`).
  const [kopf, ...folge] = String(text).split("\n");
  const fett = document.createElement("strong");
  fett.textContent = kopf;
  $("frage-text").replaceChildren(fett, folge.length ? "\n" + folge.join("\n") : "");
  $("frage-ja-text").textContent = mitEingabe ? s.frageOk : s.frageJa;
  $("frage-nein-text").textContent = s.frageNein;
  // Ganz schmal steht dort nur das Kreuz.
  $("frage-nein").setAttribute("aria-label", s.frageNein);
  $("frage-feld").hidden = !mitEingabe;
  // Ein Passwort steht nie lesbar da und bleibt nach der Antwort nicht liegen.
  $("frage-eingabe").type = o.geheim ? "password" : "text";
  $("frage-eingabe").value = mitEingabe ? o.vorschlag : "";
  fokusMerken($("frage"));
  $("frage").hidden = false;
  // Der Fokus steht auf «Abbrechen», wenn etwas verloren geht: ein
  // versehentliches Enter soll nichts wegwerfen. Mit Eingabe im Feld.
  if (mitEingabe) {
    $("frage-eingabe").focus();
    $("frage-eingabe").select();
  } else {
    $("frage-nein").focus();
  }
  return new Promise((erledigt) => {
    frageOffen = { erledigt, mitEingabe };
  });
}

/* Der Fokus geht in den Dialog und beim Schliessen dorthin zurueck, wo er war
 * (seit 3.5.0; WCAG 2.4.3). Bis 3.1.0 blieb er bei Hilfe, Impressum und
 * Versionshinweisen hinter dem Fenster stehen: wer mit der Tastatur arbeitet,
 * kam nicht hinein, und nach dem Schliessen begann er wieder ganz oben. */
const fokusVorher = {};
function fokusMerken(huelle) {
  // Schon offen (Sprachwechsel, naechste Seite): der alte Ort gilt weiter.
  if (huelle.hidden) fokusVorher[huelle.id] = document.activeElement;
}
function fokusZurueck(huelle) {
  const ziel = fokusVorher[huelle.id];
  delete fokusVorher[huelle.id];
  if (ziel && ziel.isConnected && ziel !== document.body) ziel.focus({ preventScroll: true });
}

function frageSchliessen(ja) {
  const offen = frageOffen;
  frageOffen = null;
  $("frage").hidden = true;
  fokusZurueck($("frage"));
  if (!offen) return;
  if (offen.mitEingabe) {
    offen.erledigt(ja ? $("frage-eingabe").value : null);
    $("frage-eingabe").value = "";
  } else {
    offen.erledigt(Boolean(ja));
  }
}

// `let`: `tests/test_oberflaeche.js` antwortet hier selbst, statt zu klicken.
let frageWeg = frageZeigen;

function frage(text) { return frageWeg(text, {}); }
function eingabe(text, vorschlag) {
  return frageWeg(text, { vorschlag: String(vorschlag == null ? "" : vorschlag) });
}

function passwortFrage(text) { return frageWeg(text, { vorschlag: "", geheim: true }); }

/* Die Vorgaben der IT aus `/api/zustand` (seit 2.9.0). Ohne Vorgaben ein
 * leeres Objekt: dann gilt jede Abfrage darauf als «nicht vorgegeben». */
function vorgaben() {
  return (z.zustand && z.zustand.vorgaben) || {};
}

function el(tag, klasse, text) {
  const e = document.createElement(tag);
  if (klasse) e.className = klasse;
  if (text != null) e.textContent = text;
  return e;
}

// Eine Zeile im Meldungsbereich (`#fehler`), die weiss, wie ihr Satz entsteht.
// Bis 2.10.0 stand dort der Satz in der Sprache des Augenblicks: wer eine
// Datei auf Deutsch las und auf Franzoesisch umstellte, behielt «1
// Tabellenblaetter, zeilenweise gelesen». `gib` liefert den Satz in der
// aktuellen Sprache; `meldungenNeuSetzen()` ruft es beim Sprachwechsel.
const MELDUNGSZEILEN = [];

/* Seit 3.0.0 ist jede Meldung ein Banner:
 * Zeichen vorne, Satz, X zum Schliessen. Drei Stufen, je hell hinterlegt:
 * grau `info` (gelesen, gezaehlt), orange `warn` (ein Teil ist NICHT
 * geprueft, ein leerer Befund, eine Datei, die es nicht gibt), rot `fehler`.
 * Die Stufe eines Hinweises haengt an seinem Schluessel, nicht am Satz. */
const WICHTIGE_HINWEISE = new Set([
  "mail_tief", "mail_innen_unlesbar", "kodierung_gemischt",
  "pdf_ohne_text", "pdf_bildseiten", "pdf_erkannt", "pdf_bildtext",
  "bilder_gelesen", "nicht_gelesen_buero",
  "docx_nicht_maskiert", "word_direkt_nicht", "docx_leer", "bild_erkannt",
  "bild_ohne_text"]);

/* Hinweise beim Lesen einer Datei. Ein Banner nur, wo es etwas zu tun gibt.
 *
 * STILL: das Layout geht im Text verloren; die maskierte Datei behaelt es.
 * RUHIG: Teile, die nicht im Text stehen, also nicht an die KI gehen, und die
 * die maskierte Datei entfernt (PDF: `_aufraeumen` in `pdf_maske.py`, danach
 * nachgelesen) oder mitmaskiert (Word: `docx_maske.lesetext` liest Kopf- und
 * Fusszeilen, Kommentare, Fussnoten). Sie kommen zusammen in EINE graue Zeile.
 * ⚠️ NICHT ruhig: `nicht_gelesen_buero`. In Excel, PowerPoint und
 * OpenDocument ersetzt die Datei nur Werte, die im Text gefunden wurden; ein
 * Name, der nur in einem ungelesenen Teil steht (Einbettung), bliebe stehen.
 * Kommentare, Links und Diagramme liest `nebentexte.py` seit 3.5.0 mit. */
const STILLE_HINWEISE = new Set(["pdf_seiten"]);
const RUHIGE_HINWEISE = {
  pdf_links: ["r_links"], pdf_metadaten: ["r_angaben"],
  pdf_anhaenge: ["r_anhaenge"], pdf_notizen: ["r_notizen"],
  nicht_gelesen: null,   // die Teile kommen vom Server (`werte.teile`)
};

function istRuhig(h) {
  return Object.prototype.hasOwnProperty.call(RUHIGE_HINWEISE, hinweisSchluessel(h));
}

function ruhigSatz(ruhig) {
  const tab = t().hinweise || {};
  const teile = [];
  for (const h of ruhig) {
    const namen = RUHIGE_HINWEISE[hinweisSchluessel(h)] || ((h.werte || {}).teile || []);
    for (const n of namen) {
      const wort = tab[n] || n;
      if (!teile.includes(wort)) teile.push(wort);
    }
  }
  return (tab.nicht_uebernommen || "").split("{teile}").join(teile.join(", "));
}

/* Die Hinweise des Lesers in den Meldungsbereich. `weg(h)` laesst einzelne
 * aus (die Doppelung mit einer Fehlerzeile). */
function leseHinweiseZeigen(liste, weg) {
  const ruhig = [];
  const zeilen = [];   // [gib, stufe] je Hinweis
  for (const h of (liste || [])) {
    if (weg && weg(h)) continue;
    if (STILLE_HINWEISE.has(hinweisSchluessel(h))) continue;
    if (istRuhig(h)) { ruhig.push(h); continue; }
    if (!hinweisText(h)) continue;
    zeilen.push([() => hinweisText(h), hinweisStufe(h)]);
  }
  if (ruhig.length) zeilen.push([() => ruhigSatz(ruhig), "info"]);
  // Seit 3.1.0: ab zwei Hinweisen EIN Banner mit einem Satz,
  // orange, sobald einer davon zu pruefen ist; die einzelnen Hinweise stehen
  // darunter hinter «Details». Ein einzelner Hinweis bleibt, wie er ist.
  if (zeilen.length === 1) {
    $("fehler").append(meldungsZeile("hinweis", zeilen[0][0], zeilen[0][1]));
  } else if (zeilen.length > 1) {
    const warn = zeilen.some(([, s]) => s === "warn");
    $("fehler").append(meldungsZeile(
      "hinweis", () => (warn ? t().leseSammelWarn : t().leseSammelInfo),
      warn ? "warn" : "info", zeilen.map(([gib]) => gib)));
  }
}

function hinweisStufe(h) {
  return WICHTIGE_HINWEISE.has(hinweisSchluessel(h)) ? "warn" : "info";
}

const BANNER_ZEICHEN = {
  info: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z", "M12 16v-4", "M12 8h.01"],
  warn: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20Z", "M12 16v-4", "M12 8h.01"],
  fehler: ["M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z",
           "M12 9v4", "M12 17h.01"],
  zu: ["M18 6 6 18", "M6 6l12 12"],
};

function meldungsZeile(klasse, gib, stufe, einzeln) {
  const art = stufe || (/fehler-text/.test(klasse) ? "fehler" : "info");
  const banner = el("div", "banner banner-" + art + " " + klasse);
  banner.setAttribute("role", art === "fehler" ? "alert" : "status");
  const satz = el("p", "banner-text", gib());
  const zu = el("button", "banner-zu");
  zu.type = "button";
  zu.setAttribute("aria-label", t().schliessen);
  zu.append(zeichenSinnbild("zu", BANNER_ZEICHEN));
  zu.addEventListener("click", () => banner.remove());
  // Die einzelnen Saetze hinter «Details» (seit 3.1.0), je einer eine Zeile,
  // jede mit eigenem `gib`, damit auch sie die Sprache wechseln.
  const details = [];
  let rumpf = satz;
  if (einzeln && einzeln.length) {
    rumpf = el("div", "banner-rumpf");
    const auf = el("details", "banner-details");
    const titel = el("summary", "", t().details);
    details.push([titel, () => t().details]);
    const liste = el("ul");
    for (const g of einzeln) {
      const li = el("li", "", g());
      details.push([li, g]);
      liste.append(li);
    }
    auf.append(titel, liste);
    rumpf.append(satz, auf);
  }
  banner.append(zeichenSinnbild(art, BANNER_ZEICHEN), rumpf, zu);
  // Abgehaengte Zeilen fallen heraus; die Attrappe der Pruefung kennt
  // `isConnected` nicht und behaelt alle.
  for (let i = MELDUNGSZEILEN.length - 1; i >= 0; i--) {
    if (MELDUNGSZEILEN[i][2].isConnected === false) MELDUNGSZEILEN.splice(i, 1);
  }
  MELDUNGSZEILEN.push([satz, gib, banner, zu]);
  for (const [e, g] of details) MELDUNGSZEILEN.push([e, g, banner, zu]);
  return banner;
}
function meldungenNeuSetzen() {
  for (const [satz, gib, , zu] of MELDUNGSZEILEN) {
    satz.textContent = gib();
    zu.setAttribute("aria-label", t().schliessen);
  }
}

/* --- Serverzugriff ------------------------------------------------------ */

async function holeZustand() {
  const a = await fetch("/api/zustand");
  if (!a.ok) throw serverFehler({}, a.status);
  return a.json();
}

async function holeTags(sprache) {
  const a = await fetch("/api/tags?sprache=" + encodeURIComponent(sprache));
  if (!a.ok) throw serverFehler({}, a.status);
  return a.json();
}

/* Die Kennung des laufenden Durchgangs (gewuerfelt in `warteAuf`). Damit
 * zeigt der Balken den eigenen Stand, nicht den des Nachbarn auf demselben
 * Server, und «Abbrechen» beendet genau diese Arbeit (Gemini G6). */
function laufKopf(mehr) {
  return Object.assign(z.laufKennung ? { "X-Maschera-Lauf": z.laufKennung } : {}, mehr || {});
}

function neueKennung() {
  // Kein `randomUUID`: das gibt es nur ueber https oder auf dem eigenen Geraet.
  const zahlen = window.crypto.getRandomValues(new Uint8Array(16));
  return [...zahlen].map((n) => n.toString(16).padStart(2, "0")).join("");
}

function laufBeenden(kennung) {
  if (!kennung) return;
  // `keepalive`: auch beim Schliessen der Seite kommt es noch an.
  fetch("/api/abbruch", {
    method: "POST", keepalive: true,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lauf: kennung }),
  }).catch(() => { /* der Server ist weg; dann laeuft dort auch nichts */ });
}

/* Ein Formular mit einer Datei schicken. Ueber ein langsames Netz dauerte das
 * Uebertragen laenger als das Rechnen, und es sah aus, als rechne MASCHERA
 * (Meldung 25.12.2026). `fetch` nennt keine gesendeten Bytes, `XMLHttpRequest`
 * schon; darum geht eine grosse Datei diesen Weg. Zurueck kommt in beiden
 * Faellen eine `Response`. */
const UEBERTRAGUNG_AB = 300 * 1024;
function sende(weg, formular, groesse, signal) {
  if (!(groesse > UEBERTRAGUNG_AB) || !window.XMLHttpRequest) {
    return fetch(weg, { method: "POST", headers: laufKopf(), body: formular, signal: signal });
  }
  return new Promise((ja, nein) => {
    const x = new XMLHttpRequest();
    const stand = (art, e) => {
      const alt = z.uebertragung;
      z.uebertragung = {
        art: art, seit: alt && alt.art === art ? alt.seit : (window.performance || Date).now(),
        anteil: e && e.lengthComputable && e.total ? e.loaded / e.total : null,
      };
      document.dispatchEvent(new Event("uebertragung"));
    };
    const abbrechen = () => x.abort();
    const ende = () => {
      z.uebertragung = null;
      if (signal) signal.removeEventListener("abort", abbrechen);
    };
    const abgebrochen = () => { ende(); nein(new DOMException("Abgebrochen", "AbortError")); };
    if (signal && signal.aborted) { abgebrochen(); return; }
    x.open("POST", weg);
    for (const [k, v] of Object.entries(laufKopf())) x.setRequestHeader(k, v);
    x.responseType = "blob";
    x.upload.onprogress = (e) => stand("hoch", e);
    x.upload.onloadend = () => { z.uebertragung = null; document.dispatchEvent(new Event("uebertragung")); };
    x.onprogress = (e) => stand("runter", e);
    x.onload = () => {
      ende();
      const kopf = new Headers();
      for (const zeile of x.getAllResponseHeaders().trim().split(/[\r\n]+/)) {
        const [name, ...wert] = zeile.split(":");
        if (name) kopf.append(name.trim(), wert.join(":").trim());
      }
      ja(new Response(x.response, { status: x.status, headers: kopf }));
    };
    // Derselbe Fehler wie bei `fetch`, damit dieselbe Meldung erscheint.
    x.onerror = () => { ende(); nein(new TypeError("Failed to fetch")); };
    x.onabort = abgebrochen;
    if (signal) signal.addEventListener("abort", abbrechen);
    stand("hoch");
    x.send(formular);
  });
}

/* Eine Restzeit ist eine Schaetzung, und sie soll auch so aussehen. Volle
 * Sekunden, keine Nachkommastelle — «noch etwa 4,3 s» taeuscht eine
 * Genauigkeit vor, die die Hochrechnung nicht hat. Nebenbei entfaellt
 * damit die Frage nach dem Dezimaltrennzeichen in vier Sprachen. */
function restWort(ms) {
  const s = Math.round(ms / 1000);
  if (s < 60) return Math.max(1, s) + " s";
  const m = Math.round(s / 60);
  return m + " min";
}

async function maskiere(text, signal) {
  const a = await fetch("/api/anonymisieren", {
    signal: signal,
    method: "POST",
    headers: laufKopf({ "Content-Type": "application/json" }),
    body: JSON.stringify({ text: text, woerterbuch: true,
                           regeln: true })
  });
  const d = await a.json().catch(() => ({}));
  if (!a.ok) throw serverFehler(d, a.status);
  return d;
}

// Word direkt (seit 3.0.0): dieselbe Kette, aber ueber die ganze Datei
// (Kopfzeilen, Kommentare …), damit das Woerterbuch auch dort gilt. Die Antwort
// zeigt den Koerper, derselbe Text wie nach dem Einlesen.
async function maskiereWord(datei, signal) {
  const f = new FormData();
  f.append("datei", datei);
  f.append("als", "docx");
  f.append("woerterbuch", "true");
  f.append("regeln", "true");
  const a = await sende("/api/anonymisieren", f, datei.size, signal);
  const d = await a.json().catch(() => ({}));
  if (!a.ok) throw serverFehler(d, a.status);
  return d;
}

// Das maskierte Dokument (Word maskiert, PDF geschwaerzt), gebaut aus dem
// Woerterbuch, wie es JETZT ist: Masken, die in 02 von Hand geaendert
// wurden, gelten auch in der Datei.
async function holeDokument(datei, woerterbuch, tags, signal) {
  const f = new FormData();
  f.append("datei", datei);
  f.append("woerterbuch", JSON.stringify(woerterbuch || {}));
  f.append("tags", tags === false ? "0" : "1");
  const a = await sende("/api/dokument", f, datei.size, signal);
  if (!a.ok) {
    const d = await a.json().catch(() => ({}));
    throw serverFehler(d, a.status);
  }
  // Der Name kommt vom Server: wie die abgelegte Datei,
  // maskiert, mit `_tags` oder `_black`.
  const name = dateinameAus(a);
  // Was die Nachlese noch fand: die Datei kommt
  // trotzdem, und die Oberflaeche sagt, welcher Platzhalter wo stehen blieb.
  let rest = [];
  try { rest = JSON.parse(a.headers.get("X-Maschera-Rest") || "[]"); }
  catch (e) { rest = []; }
  if (!Array.isArray(rest)) rest = [];
  return { blob: await a.blob(), name: name, rest: [...rest, ...namenImDateinamen(datei.name, woerterbuch)] };
}

/* «Lohn_Beat-Zumsteg.pdf» verraet, was die Datei verdeckt. Den Namen aendert
 * MASCHERA nicht, er steht als Stelle in derselben Meldung. Es zaehlen ganze
 * Woerter ab drei Zeichen mit einem Buchstaben: «2026» steht in jedem zweiten Namen. */
function namenImDateinamen(name, woerterbuch) {
  const woerter = (s) => String(s).normalize("NFC").toLowerCase().match(/[\p{L}\p{M}\d]+/gu) || [];
  const da = new Set(woerter(name));
  return Object.entries(woerterbuch || {}).filter(([, wert]) => {
    const w = woerter(wert).filter((x) => x.length > 2);
    return w.some((x) => /\p{L}/u.test(x)) && w.every((x) => da.has(x));
  }).map(([ph]) => ({ werte: { platzhalter: ph.slice(1, -1), ort: "dateiname" } }));
}

/* Der Teil der Datei in Worten. Unbekannte Teile bleiben, wie sie heissen. */
function teilName(teil) {
  const n = t().teilNamen || {};
  const nr = (/(\d+)\.xml$/i.exec(teil) || ["", ""])[1];
  const art = /worksheets\/sheet/i.test(teil) ? "blatt" : /sharedstrings/i.test(teil) ? "zellen"
    : /^word\/document\.xml$/i.test(teil) ? "haupt" : /header/i.test(teil) ? "kopf"
    : /footer/i.test(teil) ? "fuss" : /comment/i.test(teil) ? "kommentar"
    : /slides\/slide/i.test(teil) ? "folie" : /notesslides/i.test(teil) ? "notiz"
    : /^docprops\/|^meta\.xml$/i.test(teil) ? "eigen" : /^content\.xml$/i.test(teil) ? "inhalt"
    : /settings\.xml$/i.test(teil) ? "dateieinst" : "";
  return art && n[art] ? n[art].replace("{n}", nr) : teil;
}

/* Die Stellen zur Warnung: «TIME_2 (Haupttext)», je Eintrag eine, zum
 * Aufklappen unter dem Satz (seit 3.1.0). Nur Platzhalter und Teil, wie der
 * Server sie meldet; nie ein Wert. */
function restStellen(rest) {
  // Je Platzhalter eine Zeile mit allen Orten.
  const orte = new Map();
  for (const r of rest) {
    const w = (r && r.werte) || {};
    const ph = typeof w.platzhalter === "string" ? w.platzhalter : "";
    const teil = typeof w.teil === "string" ? w.teil
      : w.ort === "text" ? t().restOrtText : w.ort === "angaben" ? t().restOrtAngaben
        : w.ort === "dateiname" ? t().restOrtName : "";
    const ort = w.teil ? teilName(teil) : teil;
    if (!ph && !ort) continue;
    if (!orte.has(ph)) orte.set(ph, new Set());
    if (ort) orte.get(ph).add(ort);
  }
  const zeilen = [...orte].map(([ph, o]) => {
    const liste = [...o].join(", ");
    return ph && liste ? `${ph} (${liste})` : ph || liste;
  });
  return zeilen.join("\n") || t().dokumentRestOhneOrt;
}

// Eine Datei wird ueber `/api/lesen` gelesen, nicht ueber
// `/api/anonymisieren`. Dessen Dateizweig bleibt — er steht im Vertrag, und
// die Kommandozeile braucht ihn —, aber die Oberflaeche geht ihn nicht.

/* Was der Server sicher abweist, sagt schon der Browser: ein Video von 60 MB
 * war sonst zehn Sekunden unterwegs, bevor «wird nicht gelesen» kam (Meldung
 * 23.12.2026). Die Liste kommt vom Server (`/api/zustand`); fehlt sie,
 * entscheidet er wie bisher. Alte Office-Formate stehen darin, ihre Absage
 * nennt den Ausweg. */
function vorabAbsage(datei) {
  const st = z.zustand || {};
  const name = String(datei.name || "");
  const punkt = name.lastIndexOf(".");
  const endung = punkt > 0 ? name.slice(punkt).toLowerCase() : "";
  if (endung && Array.isArray(st.formate) && !st.formate.includes(endung)
      && !(st.formate_alt || []).includes(endung)) {
    return serverFehler({ fehler: endung, fehler_schluessel: "format_unbekannt",
      fehler_werte: { endung: endung, moeglich: st.formate.join(", ") } }, 400);
  }
  if (st.max_mb && datei.size > st.max_mb * 1024 * 1024) {
    return serverFehler({ fehler: "413", fehler_schluessel: "datei_zu_gross",
      fehler_werte: { mb: st.max_mb } }, 413);
  }
  return null;
}

async function liesDatei(datei, signal, ganz) {
  const absage = vorabAbsage(datei);
  if (absage) throw absage;
  // Ein eigener Endpunkt, der NUR liest: ein Ablegen soll nicht die ganze
  // Kette fahren. Siehe die Begruendung an `/api/lesen` in `app/serve.py`.
  const f = new FormData();
  f.append("datei", datei);
  // Word samt Kopfzeilen und Kommentaren, fuer mehrere Dateien auf einmal.
  if (ganz) f.append("ganz", "1");
  const a = await sende("/api/lesen", f, datei.size, signal);
  const d = await a.json().catch(() => ({}));
  if (!a.ok) {
    // Der Grund ist wichtiger als der Status: ein gescanntes PDF ohne
    // Textebene landet hier, und der Server sagt ausdruecklich, dass ein
    // leerer Befund KEINE Entwarnung ist.
    const e = serverFehler(d, a.status);
    e.hinweise = d.hinweise || [];
    throw e;
  }
  return d;
}

/* Ein PDF mit Passwort: zurueck kommt dieselbe Datei ohne (seit 3.5.0). Sie
 * bleibt im Speicher des Browsers wie jede abgelegte Datei. */
async function entsperre(datei, passwort, signal) {
  const f = new FormData();
  f.append("datei", datei);
  f.append("passwort", passwort);
  const a = await sende("/api/entsperren", f, datei.size, signal);
  if (!a.ok) throw serverFehler(await a.json().catch(() => ({})), a.status);
  return new File([await a.blob()], datei.name, { type: "application/pdf" });
}

/* Der Name der Datei aus der Antwort; `filename*` traegt ihn in UTF-8. */
function dateinameAus(antwort) {
  const kopf = antwort.headers.get("Content-Disposition") || "";
  const utf = /filename\*=UTF-8''([^;]+)/i.exec(kopf);
  const einfach = /filename="?([^";]+)"?/i.exec(kopf);
  try { return utf ? decodeURIComponent(utf[1]) : einfach ? einfach[1] : ""; }
  catch (e) { return ""; }
}

/* Eine vom KI-Werkzeug bearbeitete Datei mit den echten Werten (seit 3.5.0). */
async function holeRueckweg(datei, woerterbuch, signal) {
  const f = new FormData();
  f.append("datei", datei);
  f.append("woerterbuch", JSON.stringify(woerterbuch || {}));
  const a = await sende("/api/dokument-zurueck", f, datei.size, signal);
  if (!a.ok) throw serverFehler(await a.json().catch(() => ({})), a.status);
  let stand = {};
  try { stand = JSON.parse(a.headers.get("X-Maschera-Rueckweg") || "{}"); }
  catch (e) { stand = {}; }
  return { blob: await a.blob(), name: dateinameAus(a), ersetzt: Number(stand.ersetzt) || 0,
    fehlend: Array.isArray(stand.fehlend) ? stand.fehlend.map(String) : [] };
}

async function zurueckwandeln(text, woerterbuch) {
  const a = await fetch("/api/zurueckwandeln", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text: text, woerterbuch: woerterbuch }),
  });
  const d = await a.json().catch(() => ({}));
  if (!a.ok) throw serverFehler(d, a.status);
  return d;
}

async function holeVorlieben() {
  const a = await fetch("/api/vorlieben");
  if (!a.ok) throw serverFehler({}, a.status);
  return a.json();
}

async function setzeVorlieben(klartext, auchBspd) {
  const a = await fetch("/api/vorlieben", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ klartext: klartext, auch_bspd: !!auchBspd }),
  });
  const d = await a.json().catch(() => ({}));
  if (!a.ok) throw serverFehler(d, a.status);
  return d;
}

async function holeRegeln() {
  const a = await fetch("/api/regeln");
  if (!a.ok) throw serverFehler({}, a.status);
  return a.json();
}

async function setzeRegeln(yaml, an) {
  const a = await fetch("/api/regeln", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ yaml: yaml, an: an !== false }),
  });
  const d = await a.json().catch(() => ({}));
  if (!a.ok) throw serverFehler(d, a.status);
  return d;
}

async function holeEinstellungen() {
  const a = await fetch("/api/einstellungen");
  if (!a.ok) throw serverFehler({}, a.status);
  return a.json();
}

async function setzeEinstellungen(e) {
  const a = await fetch("/api/einstellungen", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(e),
  });
  const d = await a.json().catch(() => ({}));
  if (!a.ok) throw serverFehler(d, a.status);
  return d;
}

async function holeVorlagen() {
  const a = await fetch("/api/vorlagen");
  if (!a.ok) throw serverFehler({}, a.status);
  return a.json();
}

async function setzeVorlagen(liste) {
  const a = await fetch("/api/vorlagen", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ vorlagen: liste }),
  });
  const d = await a.json().catch(() => ({}));
  if (!a.ok) throw serverFehler(d, a.status);
  return d;
}

export { $, BEISPIEL, DIENSTE, eingabe, el, entwerteteReste, farbe, fehlerText, frage,
  frageSchliessen, FREQUENT, GRUPPE_VON, gruppenSetzen, hinweisSchluessel, hinweisText,
  holeDokument, holeEinstellungen, holeRegeln, holeRueckweg, holeTags, holeVorlagen, holeVorlieben, holeZustand,
  laufBeenden, leseHinweiseZeigen, entsperre, liesDatei, passwortFrage, markdownZurueck, maskeAdresse, maskiere,
  maskiereWord, meldungenNeuSetzen, meldungsZeile, meldungText, neueKennung, neuladenErlauben,
  neuladenErlaubt, oberflaecheSetzen, PH_RE, restStellen, restWort, serverFehler, setzeEinstellungen,
  setzeRegeln, setzeVorlagen, setzeVorlieben, SRC_STYLE, t, TAG_GRUPPEN, themaAnwenden, typOf,
  vorgaben, warnungText, z, zerschlageneErgaenzen, zurueckwandeln, fokusMerken, fokusZurueck };
