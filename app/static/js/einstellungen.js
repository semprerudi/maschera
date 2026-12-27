/* MASCHERA, Oberflaeche: Der Dialog Einstellungen: Befunde, Abbrechen, Suche, Dienste, Schrift und Fenster, Prompt-Vorlagen.
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`.
 */

"use strict";

import { I18N } from "./texte.js";
import { $, DIENSTE, eingabe, el, entwerteteReste, farbe, fehlerText, fokusMerken, fokusZurueck,
        frage, holeEinstellungen, holeRegeln, holeVorlagen, holeVorlieben, markdownZurueck,
        meldungText, serverFehler, setzeEinstellungen, setzeVorlagen, setzeVorlieben, t,
        TAG_GRUPPEN, themaAnwenden, vorgaben, warnungText, z,
        zerschlageneErgaenzen } from "./grund.js";
import { KNOPFBILDER, zeichenSinnbild } from "./sinnbilder.js";
import { imEigenenFenster, zeichneDienstmenu } from "./menue.js";
import { fokusOhneSprung, spracheMarkieren, zeichne } from "./ansicht.js";
import { meldeKopf } from "./vokabular.js";
import { suchStand } from "./start.js";

/* ========================================================================
 * Einstellungen
 * ==================================================================== */

/* Die Beschriftungen von Klartext und Regeln, bei jedem Sprachwechsel aus
 * `zeichneBeschriftung`. Seit 2.10.0 hier und nicht mehr in `karten.js`:
 * dort waere die Datei mit dem Titel der Regeln der IT ueber die Grenze der
 * Wache gegen den Monolithen gewachsen (test_oberflaeche 64).
 */
function beschrifteRegeln(s) {
  $("einst-klartext-titel").textContent = s.klartextT;
  $("einst-klartext-hilfe").textContent = s.klartextH;
  $("einst-regeln-titel").textContent = s.regelnT;
  $("einst-regeln-hilfe").textContent = s.regelnH;
  $("regeln-wort").textContent = s.regelnWort;
  $("regeln-anleitung-titel").textContent = s.regelnAnleitung;
  const liste = $("regeln-anleitung-liste");
  liste.replaceChildren();
  // Ein drittes Feld markiert eine Unterzeile (die Formen von value_form).
  for (const [feld, text, unter] of s.regelnFelder) {
    const dt = document.createElement("dt");
    if (unter) dt.className = "unter";
    dt.textContent = feld;
    const dd = document.createElement("dd");
    dd.textContent = text;
    liste.append(dt, dd);
  }
  $("einst-regeln-zentral-titel").textContent = s.regelnZentral;
  $("regeln-speichern-text").textContent = s.regelnSpeichern;
}

/* Die Regeln der IT ueber den eigenen (seit 2.10.0, D9-D8).
 *
 * Bis dahin erfuhr ein Benutzer von ihnen erst durch eine Absage beim
 * Speichern (`regeln_kennung_zentral`), und mit abgeschalteten eigenen Regeln
 * wirkten Regeln weiter, die er nirgends sah. Bezeichnung und Platzhalter
 * kommen vom Server, deshalb nur `textContent`.
 */
function zeichneRegelnZentral(liste) {
  const regeln = Array.isArray(liste) ? liste : [];
  const ul = $("einst-regeln-zentral-liste");
  ul.replaceChildren();
  regeln.forEach((r) => {
    const li = document.createElement("li");
    li.textContent = (r.bezeichnung || r.id || "") + " · [" + (r.platzhalter || "") + "]";
    ul.appendChild(li);
  });
  $("einst-regeln-zentral").hidden = regeln.length === 0;
}

function zeichneDienstliste() {
  const ziel = $("einst-dienste");
  ziel.replaceChildren();
  // Dienste der IT (seit 2.9.0): sichtbar, aber nicht zu aendern. Der Server
  // uebernaehme Aenderungen ohnehin nicht; Felder, die sich bedienen lassen
  // und nichts bewirken, waeren schlimmer als gesperrte.
  const fest = z.diensteFest === true;
  $("einst-dienste-fest").hidden = !fest;
  $("knopf-dienst-neu").disabled = fest;
  dienstAlphabetisch(z.dienste).forEach((d) => {
    const zeile = el("div", "dienstzeile");
    const name = document.createElement("input");
    name.disabled = fest;
    name.value = d.name; name.placeholder = t().dienstFeldName;
    name.setAttribute("aria-label", t().dienstFeldName);
    name.addEventListener("change", (e) => {
      d.name = e.target.value; zeichne();
    });
    const url = document.createElement("input");
    url.value = d.url; url.placeholder = "https://…"; url.spellcheck = false;
    url.setAttribute("aria-label", d.name + " · " + t().dienstFeldAdresse);
    url.disabled = fest;
    if (d.falsch === "name") name.classList.add("falsch");
    if (d.falsch === "url") url.classList.add("falsch");
    url.addEventListener("change", (e) => { d.url = e.target.value; });
    const weg = el("button", "kreuz");
    weg.type = "button";
    weg.append(zeichenSinnbild("schliessen", KNOPFBILDER));
    weg.title = t().dienstWeg;
    weg.setAttribute("aria-label", t().dienstWeg);
    zeile.classList.add("mit-kreuz");
    weg.addEventListener("click", () => {
      z.dienste.splice(z.dienste.indexOf(d), 1);
      if (!z.dienste.some((x) => x.id === z.dienst) && z.dienste.length) {
        z.dienst = z.dienste[0].id;
      }
      zeichneDienstliste(); zeichneDienstmenu(); zeichne();
    });
    weg.disabled = fest;
    zeile.append(name, url, weg);
    ziel.append(zeile);
  });
  // Nur aktiv, wenn ein Vorgabedienst fehlt.
  const vorgabe = $("knopf-dienste-vorgabe");
  if (vorgabe) {
    const da = new Set(z.dienste.map((d) => d.id));
    vorgabe.disabled = fest || DIENSTE.every((d) => da.has(d.id));
  }
}

/* Alle 47 Tags, die besonders schuetzenswerten sichtbar anders. `CANTON`
 * ist `tag_only` und laesst sich nicht umlegen — ein Schalter dafuer waere
 * eine Einstellung ohne Wirkung.
 */
function zeichneTagwolke() {
  const ziel = $("einst-tags");
  const st = t();
  ziel.replaceChildren();
  const uebrig = new Set(Object.keys(z.tags));
  const gruppen = Object.keys(TAG_GRUPPEN).concat(["rest"]);
  for (const g of gruppen) {
    const tags = (g === "rest" ? [...uebrig].sort()
                               : TAG_GRUPPEN[g].filter((x) => z.tags[x]));
    if (!tags.length) continue;
    ziel.append(el("h4", "tagsgruppe", (st.gruppen || {})[g] || g));
    const wolke = el("div", "tagwolke");
    for (const tag of tags) {
      uebrig.delete(tag);
      wolke.append(tagKnopf(tag));
    }
    ziel.append(wolke);
  }
  // Neu gezeichnet nach jedem Umlegen: das Suchwort gilt weiter.
  einstFiltern();
}

/* Die Beschreibung steht IM Knopf, nicht im Titel. Wer `ZSR_RCC` oder
 * `EWID` nicht kennt, kann nicht entscheiden, ob er es im Klartext lassen
 * will — und genau das ist hier die Frage. Ein `title` erscheint erst nach
 * einer Sekunde Zeigen und nie auf einem Tastfeld.
 */
function tagKnopf(tag) {
  const meta = z.tags[tag] || {};
  const an = z.klartext.includes(tag);
  const b = el("button", meta.bspd ? "bspd" : null);
  b.type = "button";
  b.setAttribute("aria-pressed", String(an));
  // Dieselben Farben wie im Text und im Kontextmenue: ein Tag, der dreimal
  // anders aussieht, muss dreimal neu gelernt werden.
  const c = farbe(tag);
  const punkt = el("i");
  if (!an) punkt.style.background = c[1];
  b.append(punkt);
  if (meta.bspd) b.append(el("span", "warn", "\u26a0"));
  const name = el("span", "tagname", tag);
  if (!an) name.style.color = c[2];
  b.append(name);
  if (meta.bezeichnung) b.append(el("span", "tagwort", meta.bezeichnung));
  // Von der IT vorgeschrieben (seit 2.9.0): bleibt maskiert, wie ein starrer
  // Tag nicht umlegbar. Der Server weist es ohnehin ab; der Schalter soll es
  // vorher sagen, nicht hinterher.
  if ((vorgaben().pflicht_tags || []).includes(tag)) {
    b.classList.add("starr", "pflicht");
    b.disabled = true;
    b.title = t().pflichtHinweis;
    b.setAttribute("aria-label", tag + ": " + t().pflichtHinweis);
  } else if (meta.aktion && meta.aktion !== "mask") {
    b.classList.add("starr");
    b.disabled = true;
    b.title = t().starrHinweis;
  } else {
    b.addEventListener("click", () => tagUmlegen(tag, meta));
  }
  return b;
}

const NAMEN_NAHE = ["ORG", "JOBTITLE"];

async function tagUmlegen(tag, meta) {
  const an = z.klartext.includes(tag);
  // Beim EINschalten eines besonders schuetzenswerten Tags fragen. Der
  // Server verlangt `auch_bspd` und wiese es sonst mit 400 ab — aber die
  // Rueckfrage ist nicht bloss Formsache: bei einem Datum kostet ein
  // Fehlgriff Lesbarkeit, bei der Religionszugehoerigkeit den Zweck des
  // ganzen Werkzeugs.
  if (!an && meta.bspd && !(await frage(t().bspdFrage.replace("{}", tag)))) {
    return;
  }
  // ORG und JOBTITLE im Klartext lassen Namen offen, die das Modell in
  // einen Treffer «Name, Funktion, Firma» zieht: auf 2000 Uebungstexten
  // 375 Namen statt keinem (Gegenpruefung 5.12.2026, G13). Kein Verbot,
  // aber nicht ohne Hinweis.
  if (!an && NAMEN_NAHE.includes(tag)
      && !(await frage(t().namenFrage.replace("{}", tag)))) {
    return;
  }
  const neu = an ? z.klartext.filter((x) => x !== tag)
                 : z.klartext.concat([tag]);
  const befund = $("einst-tags-befund");
  try {
    const d = await setzeVorlieben(neu, true);
    z.klartext = d.klartext;
    z.bspdTags = d.bspd;
    zeichne();              // die Zeile ueber dem Sendeknopf nennt die Tags
    befund.className = "einst-befund gut";
    befund.textContent = warnungText(d);
  } catch (e) {
    // Nicht stillschweigend uebernehmen. Lehnt der Server ab, bleibt der
    // Schalter, wie er war — sonst zeigte die Oberflaeche eine Einstellung als
    // gesetzt, die nirgends gilt.
    befund.className = "einst-befund schlecht";
    befund.textContent = fehlerText(e);
  }
  zeichneTagwolke();
}

/* WOHIN EIN FEHLER BEIM SPEICHERN GEHOERT (Issue #11).
 *
 * Bis 16.10.2026 landete JEDER Fehler in `#einst-befund` — und das steht im
 * Abschnitt Server. «Dienst 1 hat keinen Namen.» stand so unter Adresse und
 * Port, und wer bei den Diensten weiter unten stand, sah gar nichts: «es
 * passiert nichts».
 *
 * Unterschieden wird am SCHLUESSEL des Servers (`core/einstellungen.py`),
 * nicht am Text — der ist uebersetzt. Was keinem Abschnitt gehoert, steht in
 * der Fusszeile neben den Knoepfen.
 */
function befundFuer(e) {
  const k = String((e && e.schluessel) || "");
  if (/^dienst/.test(k)) return $("einst-dienste-befund");
  if (/^(adresse|port)_/.test(k)) return $("einst-befund");
  return $("einst-fuss-befund");
}

/* Das Feld, an dem es scheiterte, rot umranden. Die Nummer des Servers
 * zaehlt in der GESENDETEN Liste (`gesendet`), nicht in der Anzeige — die ist
 * alphabetisch. Deshalb wird das Objekt gesucht und am Objekt markiert. */
function feldMarkieren(e, gesendet) {
  const k = String((e && e.schluessel) || "");
  const w = (e && e.werte) || {};
  let d = null;
  if (k === "dienst_ohne_namen") d = gesendet[Number(w.nummer) - 1] || null;
  else if (w.name) d = gesendet.find((x) => String(x.name || "").trim() === w.name) || null;
  if (d) d.falsch = k === "dienst_ohne_namen" ? "name" : "url";
  if (/^adresse_/.test(k)) $("einst-adresse").classList.add("falsch");
  if (/^port_/.test(k)) $("einst-port").classList.add("falsch");
}

function befundeLeeren() {
  for (const id of ["einst-befund", "einst-dienste-befund",
                    "einst-fuss-befund"]) {
    $(id).className = "einst-befund";
    $(id).textContent = "";
  }
  $("einst-adresse").classList.remove("falsch");
  $("einst-port").classList.remove("falsch");
  for (const d of z.dienste) delete d.falsch;
}

/* Ein leerer Name oder eine Adresse ohne `https://` haelt den Dialog
 * offen und nennt den Grund. Zumachen und den Stand verwerfen waere die
 * schlechtere Antwort: der Anwender hat gerade etwas eingetippt.
 *
 * Der Grund steht seit 17.10.2026 BEIM ABSCHNITT, und der Dialog rollt hin.
 */
async function einstellungenSchliessen() {
  befundeLeeren();
  try {
    await sichereEinstellungen();
  } catch (e) {
    const befund = befundFuer(e);
    feldMarkieren(e, gesendeteDienste());
    befund.className = "einst-befund schlecht";
    befund.textContent = fehlerText(e);
    zeichneDienstliste();
    befund.scrollIntoView({ block: "center" });
    zeichne();
    return;
  }
  z.einstMeldung = "";
  z.einstVorher = null;
  $("einst").hidden = true;
  fokusZurueck($("einst"));
  zeichne();
}

/* WAS BEIM OEFFNEN GALT — fuer «Abbrechen».
 *
 * ⚠️ Eine TIEFE Kopie der Dienste: die Eingabefelder in
 * `zeichneDienstliste()` schreiben direkt in die Objekte von `z.dienste`
 * (`d.name = …`). Eine flache Kopie der Liste truege dieselben Objekte und
 * stellte nichts her.
 *
 * Nicht darin, weil schon gespeichert und nicht zurueckzunehmen:
 * Klartext-Tags (beim Umlegen), eigene Regeln (eigener Knopf), Tray und
 * Schmales Fenster (`merkeFenster()` sofort).
 */
function einstMomentaufnahme() {
  return {
    dienste: z.dienste.map((x) => ({ ...x })),
    dienst: z.dienst,
    eigenesFenster: z.eigenesFenster,
    thema: z.thema,
    schriftart: z.schriftart,
    schriftgroesse: z.schriftgroesse,
    adresse: $("einst-adresse").value,
    port: $("einst-port").value,
  };
}

/* Abbrechen: Knopf, Escape und der Klick auf den Hintergrund. Was nur in
 * `z` und in den Feldern stand, geht zurueck auf den Stand beim Oeffnen —
 * auch Farben und Schrift, die beim Waehlen sofort wirken. */
function einstellungenAbbrechen() {
  const m = z.einstVorher;
  if (m) {
    z.dienste = m.dienste.map((x) => ({ ...x }));
    z.dienst = m.dienst;
    z.eigenesFenster = m.eigenesFenster;
    z.thema = m.thema;
    z.schriftart = m.schriftart;
    z.schriftgroesse = m.schriftgroesse;
    $("einst-adresse").value = m.adresse;
    $("einst-port").value = m.port;
    $("schalter-fenster").setAttribute("aria-checked",
                                       String(z.eigenesFenster));
    $("einst-schriftgroesse").value = String(z.schriftgroesse);
    $("einst-schriftart").value = z.schriftart;
    themaAnwenden();
    schriftAnwenden();
    zeichnePruefknopf();
    zeichneDienstmenu();
  }
  befundeLeeren();
  z.einstMeldung = "";
  z.einstVorher = null;
  $("einst").hidden = true;
  fokusZurueck($("einst"));
  zeichne();
}

/* Einen Dialog von oben zeigen — beim Wiederoeffnen beginnen Hilfe,
 * Einstellungen und Impressum oben.
 *
 * ZWEI ELEMENTE ROLLEN, NICHT EINES:
 *
 *   `.einst-hintergrund`  rollt, sobald der Dialog hoeher ist als das
 *                         Fenster
 *   `.einst-rumpf`        rollt den Inhalt IM Dialog
 *
 * Wer nur eines zuruecksetzt, behebt es bei einer Fenstergroesse und bei
 * der anderen nicht.
 *
 * EINE Stelle fuer alle drei Dialoge: `einstellungenOeffnen()` zeigt die
 * Einstellungen, `seiteZeigen()` baut Hilfe UND Impressum in dieselbe
 * Huelle.
 */
function dialogVonOben(huelle, rumpf) {
  fokusMerken(huelle);
  huelle.hidden = false;
  huelle.scrollTop = 0;
  rumpf.scrollTop = 0;
  // Auf den Kasten, nicht auf ein Feld: ein Feld oeffnete am Handy die Tastatur.
  const kasten = huelle.querySelector("[role=dialog]");
  if (kasten && !huelle.contains(document.activeElement)) kasten.focus({ preventScroll: true });
}

/* Eigene Regeln ein und aus. Aus heisst:
 * der Text bleibt stehen, ist aber nicht bearbeitbar, und nichts davon
 * wird angewendet. Ohne eigene Datei stehen dort zwei Beispiele. */
function regelnSchalterZeigen(an) {
  z.regelnAn = an;
  $("schalter-regeln").setAttribute("aria-checked", String(an));
  $("einst-regeln").disabled = !an;
  $("knopf-regeln-speichern").disabled = !an;
}

/* Beim Start, nicht erst beim Oeffnen der Einstellungen: sonst fehlte nach dem
 * Neuladen ueber dem Sendeknopf, was lesbar bleibt (Gemini G4). */
async function ladeVorlieben() {
  try {
    const v = await holeVorlieben();
    z.klartext = v.klartext || [];
    z.bspdTags = v.bspd || [];
  } catch (e) { /* die Einstellungen melden es beim Oeffnen */ }
}

async function einstellungenOeffnen() {
  z.einstMeldung = "";
  dialogVonOben($("einst"), $("einst-rumpf"));
  befundeLeeren();
  z.einstVorher = einstMomentaufnahme();
  $("einst-regeln-befund").textContent = "";
  $("einst-tags-befund").textContent = "";
  try {
    const v = await holeVorlieben();
    z.klartext = v.klartext || [];
    z.bspdTags = v.bspd || [];
    if ((v.unbekannt || []).length) {
      const b = $("einst-tags-befund");
      b.className = "einst-befund schlecht";
      b.textContent = t().unbekannteTags.replace("{}", v.unbekannt.join(", "));
    }
    // Seit 2.6.0 (G6): die Datei liegt da, laesst sich aber nicht lesen.
    if (v.kaputt === true) {
      const b = $("einst-tags-befund");
      b.className = "einst-befund schlecht";
      b.textContent = t().klartextKaputt;
    }
  } catch (e) { z.klartext = []; }
  try {
    const r = await holeRegeln();
    zeichneRegelnZentral(r.zentral);
    z.regelnYaml = r.yaml || "";
    $("einst-regeln").value = z.regelnYaml;
    regelnSchalterZeigen(r.an === true);
    if (r.fehler) {
      const b = $("einst-regeln-befund");
      b.className = "einst-befund schlecht";
      b.textContent = meldungText(r.fehler, r.fehler_schluessel,
                                  r.fehler_werte);
    }
  } catch (e) {
    /* Regeln fehlen: leeres Feld ist die richtige Anzeige */
    zeichneRegelnZentral([]);
  }
  zeichneTagwolke();
  zeichneDienstliste();
  $("einst-suche").value = "";
  suchStand($("einst-suche"));
  einstFiltern();
}

/* Die Einstellungen durchsuchen (seit 2.1, Feedback 20.10.2026).
 *
 * Trifft das Wort einen Abschnittstitel oder seine Erklaerung, steht der
 * ganze Abschnitt da. Sonst bleibt ein Abschnitt, in dem es vorkommt — in
 * einer Beschriftung, einem Dienstnamen, einem Feldwert. In den Klartext-
 * Tags, der laengsten Liste, wird je Tag gefiltert, und Gruppen ohne
 * Treffer verschwinden mit ihrer Ueberschrift.
 *
 * Eine KLASSE (`suchweg`) und nicht `hidden`: die Fensterabschnitte setzt
 * das Skript schon ueber `hidden`, und die Suche darf keinen davon zeigen.
 */
let einstSucheAktiv = false;
function einstFiltern() {
  const feld = $("einst-suche");
  const q = ((feld && feld.value) || "").trim().toLowerCase();
  if (!q && !einstSucheAktiv) return;
  einstSucheAktiv = !!q;
  const rumpf = $("einst-rumpf");
  const enthaelt = (knoten) => {
    let text = (knoten.textContent || "").toLowerCase();
    for (const f of knoten.querySelectorAll("input")) {
      text += " " + String(f.value || "").toLowerCase();
    }
    return text.includes(q);
  };
  const zeigen = (k, ja) => k.classList.toggle("suchweg", !ja);
  let irgendwo = false;
  for (const teil of rumpf.querySelectorAll(".einst-teil")) {
    const kopf = [...teil.querySelectorAll("h3, .einst-hilfe")]
      .some((k) => (k.textContent || "").toLowerCase().includes(q));
    const wolken = [...teil.querySelectorAll(".tagwolke")];
    let sichtbar;
    if (!q || kopf) {
      for (const k of teil.querySelectorAll(".suchweg")) zeigen(k, true);
      sichtbar = true;
    } else if (wolken.length) {
      sichtbar = false;
      for (const w of wolken) {
        let n = 0;
        for (const b of w.children) {
          const ja = enthaelt(b);
          zeigen(b, ja);
          if (ja) n++;
        }
        zeigen(w, n > 0);
        const h = w.previousElementSibling;
        if (h && h.classList.contains("tagsgruppe")) zeigen(h, n > 0);
        if (n) sichtbar = true;
      }
    } else {
      sichtbar = enthaelt(teil);
    }
    zeigen(teil, sichtbar);
    if (sichtbar && !teil.hidden) irgendwo = true;
  }
  $("einst-keintreffer").textContent = q && !irgendwo ? t().keinTreffer : "";
}

/* Die Dienste alphabetisch nach Name, ohne Rücksicht auf Gross- und
 * Kleinschreibung; ein Eintrag ohne Namen (gerade neu angelegt) steht
 * zuletzt, damit er beim Tippen nicht davonspringt. Eine KOPIE: die Reihenfolge
 * in `z.dienste` bleibt die gespeicherte. */
function dienstAlphabetisch(liste) {
  return [...liste].sort((a, b) => {
    if (!a.name !== !b.name) return a.name ? -1 : 1;
    return String(a.name).localeCompare(String(b.name), undefined,
                                        { sensitivity: "base" });
  });
}

function dienstJetzt() {
  return z.dienste.find((d) => d.id === z.dienst) || z.dienste[0]
         || { id: "?", name: "?", url: "" };
}


/* ========================================================================
 * Prompt-Vorlagen
 *
 * ⚠️ **Nicht im Browser gespeichert**, sondern in den Einstellungen des
 * Anwenders ueber `GET|PUT /api/vorlagen`. Was nur im Fenster lebt, ist
 * nach dem Schliessen weg — und eine Vorlage, die man jedes Mal neu tippt,
 * ist keine.
 *
 * ⚠️ **Ein Prompt kann Personendaten enthalten** und laege dann dauerhaft
 * im Klartext auf der Platte. Deshalb traegt der Speichernknopf die
 * Warnung als Titel, und der Server schickt sie in jeder Antwort mit.
 *
 * ⚠️ **Der Server prueft, bevor er schreibt.** Eine abgelehnte Liste laesst
 * die bestehende Datei unberuehrt — sonst waere eine Vorlage weg, weil eine
 * ANDERE fehlerhaft war.
 * ==================================================================== */

/* ========================================================================
 * Einstellungen: Adresse, Port, Dienste, Fensterschalter
 *
 * ⚠️ Sie gehen auf die Platte. Laegen sie nur in `z`, waere jede Aenderung
 * nach dem Neuladen weg — eine Bedienung ohne Wirkung.
 *
 * ⚠️ Beim Schliessen wird gesichert, und ein abgelehnter Stand SCHLIESST
 * NICHT. Sonst verschwaende der Dialog mit den Aenderungen darin, und der
 * Grund stuende in einem Kasten, den niemand mehr sieht.
 * ==================================================================== */

/* Die Groesse skaliert die GANZE Oberflaeche: `--skala` haengt an der
 * Wurzelschriftgroesse, und weil alle Hoehen und Abstaende in `rem` stehen,
 * wachsen Knoepfe und Spalten mit.
 *
 * Die Wortmarke MASCHERA und die Bereichstitel behalten `--font-heading`.
 * Ein Werkzeug, dessen Name die Schrift wechselt, sieht nach einem anderen
 * Programm aus.
 */
const SCHRIFTEN = {
  werk: "var(--font-body)",
  serif: "Iowan Old Style, Palatino, Georgia, serif",
  mono: "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
};
// Dieselbe Liste steht in `core/einstellungen.THEMEN`; `test_api`
// Punkt 21 haelt beide gegeneinander.
const THEMEN = ["automatisch", "hell", "dunkel"];

const GROESSEN = [70, 80, 90, 100, 110, 125, 140];

function schriftAnwenden() {
  const w = document.documentElement.style;
  w.setProperty("--skala", String(z.schriftgroesse / 100));
  const familie = SCHRIFTEN[z.schriftart] || SCHRIFTEN.werk;
  w.setProperty("--textschrift", familie);
  // Die Bedienschrift bleibt immer IBM Plex. Der Schalter «Auch für Knöpfe
  // und Beschriftungen» ist seit 18.10.2026 weg (Entscheid des Anwenders):
  // die Wahl gilt nur fuer den Dokumenttext.
  w.setProperty("--ui-schrift", SCHRIFTEN.werk);
  w.setProperty("--ui-heading", "var(--font-heading)");
}

/* Die gewaehlte Sprache behalten.
 *
 * LESEN, AENDERN, SCHREIBEN — und nicht nur `{sprache}` schicken.
 * `PUT /api/einstellungen` prueft das ganze Objekt und setzt fuer jedes
 * fehlende Feld die VORGABE ein. Ein Aufruf mit nur einem Feld setzte
 * Adresse, Port, Schrift und die ganze Dienstliste zurueck — still, bei
 * einem Klick auf eine Flagge.
 *
 * Und es scheitert leise: die Sprache steht in `z` und wirkt sofort; geht
 * das Speichern schief, ist sie beim naechsten Start wieder die alte.
 */
async function merkeFenster() {
  // Lesen, aendern, schreiben — aus demselben Grund wie bei der Sprache:
  // ein `PUT` mit nur zwei Feldern setzt alle uebrigen auf die Vorgabe.
  try {
    const d = await holeEinstellungen();
    d.tray = z.tray;
    d.fenstermodus = z.fenstermodus;
    await setzeEinstellungen(d);
  } catch (e) { /* nicht gemerkt — die Bedienung laeuft trotzdem */ }
}

async function merkeSprache() {
  try {
    const d = await holeEinstellungen();
    // Solange nichts gespeichert ist, nennt der Server nur die Vorgabe: auch
    // dieselbe Sprache ist dann eine Wahl, sonst galt beim naechsten Start
    // wieder die des Geraets (Gemini G5).
    if (d.eigene !== false && d.sprache === z.sprache) return;
    d.sprache = z.sprache;
    await setzeEinstellungen(d);
  } catch (e) { /* nicht gemerkt — die Bedienung laeuft trotzdem */ }
}

async function ladeEinstellungen() {
  try {
    const d = await holeEinstellungen();
    // Seit 2.8.0 (G7): die Datei liegt da, laesst sich aber nicht lesen.
    // Es gilt die Vorgabe, und das soll man sehen, nicht erraten.
    if (d.kaputt === true) {
      const b = $("einst-dienste-befund");
      b.className = "einst-befund schlecht";
      b.textContent = t().einstKaputt;
    }
    z.diensteFest = d.dienste_fest === true;
    if (Array.isArray(d.dienste) && d.dienste.length) {
      z.dienste = d.dienste.map((x) => ({ ...x }));
      if (!z.dienste.some((x) => x.id === z.dienst)) z.dienst = z.dienste[0].id;
    }
    if (typeof d.eigenes_fenster === "boolean") {
      z.eigenesFenster = d.eigenes_fenster;
    }
    if (d.dienst && z.dienste.some((x) => x.id === d.dienst)) {
      z.dienst = d.dienst;
    }
    if (GROESSEN.includes(d.schriftgroesse)) z.schriftgroesse = d.schriftgroesse;
    if (SCHRIFTEN[d.schriftart]) z.schriftart = d.schriftart;
    // ⚠️ Die zuletzt gewaehlte Sprache. `SPRACHEN` ist die Liste im
    // Kopf der Oberflaeche; steht dort ein unbekannter Wert, bleibt die
    // Vorgabe — eine kaputte Einstellungsdatei darf die Bedienung nicht
    // in einer Sprache festsetzen, die es nicht gibt.
    if (typeof d.tray === "boolean") z.tray = d.tray;
    if (typeof d.schnittstelle_an === "boolean") {
      z.schnittstelleAn = d.schnittstelle_an;
    }
    if (Array.isArray(d.marken)) z.marken = d.marken.slice();
    if (typeof d.dokument_tags === "boolean" && imEigenenFenster()) {
      z.dokumentTags = d.dokument_tags;
    }
    if (THEMEN.includes(d.thema)) {
      z.thema = d.thema;
      themaAnwenden();
    }
    if (d.fenstermodus === "voll" || d.fenstermodus === "widget") {
      z.fenstermodus = d.fenstermodus;
    }
    const sprache = d.eigene === false ? spracheDesGeraets(d.sprache) : d.sprache;
    if (sprache && I18N[sprache]) {
      z.sprache = sprache;
      spracheMarkieren();
    }
    if (d.adresse) $("einst-adresse").value = d.adresse;
    if (d.port) $("einst-port").value = String(d.port);
    // Steht gespeichert etwas anderes als der laufende Dienst, soll der
    // Knopf das sagen — nicht erst nach dem ersten Tastendruck.
    zeichnePruefknopf();
    $("einst-schriftgroesse").value = String(z.schriftgroesse);
    $("einst-schriftart").value = z.schriftart;
    schriftAnwenden();
  } catch (e) {
    // Die Vorgabe in `z` bleibt stehen — ohne Dienste waere der Sendeknopf
    // leer, und das saehe aus wie ein kaputtes Werkzeug statt wie ein
    // fehlender Server.
  }
}

/* Beim ersten Start die erste Sprache des Geraets, die MASCHERA spricht.
 * Gespeichert wird sie erst mit der naechsten Einstellung. */
function spracheDesGeraets(sonst) {
  for (const l of navigator.languages || [navigator.language || ""]) {
    const kurz = l.slice(0, 2).toLowerCase();
    if (I18N[kurz]) return kurz;
  }
  return sonst;
}

function portFeld() {
  return $("einst-port").value.trim();
}

/* Weichen Adresse oder Port vom LAUFENDEN Dienst ab?
 *
 * Der laufende Dienst ist der, der diese Seite ausgeliefert hat. Pruefen
 * gegen eine Adresse, auf der noch niemand horcht, meldete nur «keine
 * Antwort» — richtig, aber nutzlos: die neue Adresse gilt erst nach einem
 * Neustart. Dann wird aus «Pruefen» «Speichern & neu starten».
 */
function adresseGeaendert() {
  const port = portFeld();
  if (!port) return false;
  const adr = $("einst-adresse").value.trim() || "127.0.0.1";
  const l = window.location || {};
  return adr !== String(l.hostname || "") || port !== String(l.port || "");
}

function kannNeuStarten() {
  return imEigenenFenster() && Boolean(window.pywebview.api
    && typeof window.pywebview.api.neustart === "function");
}

function zeichnePruefknopf() {
  const s = t();
  const neu = adresseGeaendert();
  const k = $("knopf-pruefen");
  $("pruefen-text").textContent = !neu ? s.pruefen
    : (kannNeuStarten() ? s.neuStarten : s.nurSpeichern);
  const bild = !neu ? "pruefen" : (kannNeuStarten() ? "neustart" : "speichern");
  if (k.dataset.bild !== bild) {
    const alt = k.querySelector("svg");
    if (alt) alt.remove();
    k.prepend(zeichenSinnbild(bild, KNOPFBILDER));
    k.dataset.bild = bild;
  }
  k.classList.toggle("haupt", neu);
}

/* VOLLSTAENDIG, und zwar jedes Feld. `PUT /api/einstellungen` prueft das
 * ganze Objekt und setzt fuer jedes FEHLENDE Feld die Vorgabe ein —
 * dieselbe Falle, vor der `merkeFenster()` und `merkeSprache()` warnen.
 * Fehlte hier ein Feld, setzte jedes Schliessen des Dialogs es zurueck.
 *
 * Die beiden anderen Stellen lesen dafuer erst (`holeEinstellungen`), hier
 * nicht: `z` traegt alle Werte, gesetzt von `ladeEinstellungen()` und den
 * Schaltern.
 *
 * `tests/test_api.py` prueft den ganzen Rundlauf gegen `VORGABE` — jedes
 * Feld, damit auch der naechste neue Schluessel auffaellt.
 */
function gesendeteDienste() {
  return z.dienste.filter(
    (x) => String(x.name || "").trim() || String(x.url || "").trim());
}

async function sichereEinstellungen() {
  const d = await setzeEinstellungen({
    adresse: $("einst-adresse").value.trim() || "127.0.0.1",
    // Leeres Feld heisst: NICHTS mitschicken. Dann setzt der Server seine
    // eigene Vorgabe ein (`core/einstellungen.VORGABE_PORT`), und die steht an
    // genau einer Stelle.
    ...(portFeld() ? { port: portFeld() } : {}),
    eigenes_fenster: z.eigenesFenster,
    dienst: z.dienst,
    schriftgroesse: z.schriftgroesse,
    schriftart: z.schriftart,
    sprache: z.sprache,
    tray: z.tray,
    fenstermodus: z.fenstermodus,
    thema: z.thema,
    marken: z.marken,
    dokument_tags: z.dokumentTags,
    // Eine GANZ leere Zeile («Hinzufuegen» geklickt, nichts getippt) faellt
    // still weg (Issue #11). Eine halb ausgefuellte geht mit und wird vom
    // Server abgewiesen — dort fehlt etwas, das gemeint war.
    dienste: gesendeteDienste()
      .map((x) => ({ id: x.id, name: x.name, url: x.url })),
  });
  z.dienste = (d.dienste || []).map((x) => ({ ...x }));
  if (!z.dienste.some((x) => x.id === z.dienst) && z.dienste.length) {
    z.dienst = z.dienste[0].id;
  }
  return d;
}

/* ⚠️ Lesen aus der Zwischenablage darf der Browser verweigern — ohne
 * Berechtigung, in Firefox grundsaetzlich. Dann bekommt der Anwender den
 * Hinweis auf Ctrl+V statt eines Knopfs, der nichts tut. */
async function antwortEinfuegen() {
  const feld = $("antwort04");
  feld.focus();
  try {
    const text = await navigator.clipboard.readText();
    if (!text) return;
    antwortUebernehmen(text);
  } catch (e) {
    meldeKopf("meldung-04", t().einfuegenHinweis);
  }
}

/* Eingefuegte Antwort uebernehmen — und dabei die Markdown-Entwertung
 * zuruecknehmen.
 *
 * BEIM EINFUEGEN und nicht im Server: der Anwender soll das Ergebnis SEHEN
 * und noch anfassen koennen. Ein Text, der unterwegs still ein anderer
 * wird, ist in diesem Werkzeug das Letzte, was man will.
 *
 * Zwei Meldungen, zwei verschiedene Aussagen: was repariert wurde, und was
 * NICHT repariert werden konnte. Die zweite ist die wichtigere.
 */
function antwortUebernehmen(roh) {
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  // ⚠️ ZUERST die Entwertung, DANN die zerschlagenen. Andersherum saehe
  // `zerschlageneErgaenzen()` lauter Rueckstriche und muesste sie noch
  // einmal wegrechnen — zwei Stellen fuer dieselbe Regel.
  const { text: entwertet, anzahl } = markdownZurueck(roh);
  const { text, ergaenzt } = zerschlageneErgaenzen(entwertet, wb);
  $("antwort04").value = text;
  z.antwort04 = text;
  zeichne();
  const s = t();
  if (anzahl) meldeKopf("meldung-04", s.phEntwertet.replace("{}", String(anzahl)));
  if (ergaenzt.length) {
    meldeKopf("meldung-04", s.phErgaenzt.replace("{}", String(ergaenzt.length))
                         .replace("{liste}", ergaenzt.slice(0, 6).join(", ")));
  }
  const reste = entwerteteReste(text);
  if (reste.length) {
    meldeKopf("meldung-04", s.phKaputt.replace("{liste}", reste.slice(0, 6).join(", ")));
  }
}

async function ladeVorlagen() {
  try {
    const d = await holeVorlagen();
    z.vorlagen = Array.isArray(d.vorlagen) ? d.vorlagen : [];
    // Liegt eine Datei da, die sich nicht lesen laesst, sagt das Menue es,
    // statt wie «keine Vorlagen» auszusehen (seit 2.6.0, Gesamtanalyse G6).
    z.vorlagenKaputt = d.kaputt === true;
  } catch (e) {
    z.vorlagen = [];
  }
}

/* Schreibt und zieht danach die Serverfassung nach. Nicht die eigene Liste
 * weiterverwenden: der Server ist die Wahrheit, und wenn er etwas
 * zurechtgerueckt hat (Namen ohne Leerzeichen am Rand), soll das hier
 * ankommen. */
async function sichereVorlagen(liste) {
  try {
    const d = await setzeVorlagen(liste);
    z.vorlagen = Array.isArray(d.vorlagen) ? d.vorlagen : [];
    return null;
  } catch (e) {
    return fehlerText(e);
  }
}

async function vorlageSpeichern() {
  const text = z.prompt.trim();
  if (!text) return;
  const s = t();
  /* ⚠️ Steht eine Vorlage in der Auswahl, ist ihr Name der Vorschlag —
   * nochmals speichern heisst fast immer: dieselbe Vorlage, neuer Inhalt.
   * Bleibt der Name stehen, wird ueberschrieben, ohne zu fragen. Eine
   * Rueckfrage waere hier eine Bestaetigung dessen, was man gerade getippt
   * hat. */
  const vorschlag = z.vorlage || text.slice(0, 40);
  const name = await eingabe(s.tplName, vorschlag);
  if (!name || !name.trim()) return;
  // Gleicher Name ersetzt die alte Vorlage — der Server weist zwei gleiche
  // Namen ab, und stillschweigend danebenlegen waere die schlechtere Antwort
  // auf «nochmals speichern».
  const rest = z.vorlagen.filter(
    (v) => v.name.toLowerCase() !== name.trim().toLowerCase());
  const grund = await sichereVorlagen(
    [{ name: name.trim(), text: text }].concat(rest));
  if (!grund) z.vorlage = name.trim();
  // Neu zeichnen, damit Auswahl und Anzahl sofort stimmen; `meldeKopf()`
  // zeichnet nicht (dasselbe Muster wie beim Vokabular, 26.10.2026).
  zeichne();
  meldeKopf("meldung-03", grund ? s.tplFehler.replace("{}", grund)
                                : s.tplGesichert.replace("{}", name.trim()));
}

async function vorlageLoeschen(name) {
  const s = t();
  if (!(await frage(s.tplWeg.replace("{}", name)))) return;
  const grund = await sichereVorlagen(
    z.vorlagen.filter((v) => v.name !== name));
  if (grund) meldeKopf("meldung-03", s.tplFehler.replace("{}", grund));
  else {
    if (z.vorlage === name) z.vorlage = null;
    zeichne();
  }
}

function vorlageNehmen(v) {
  z.prompt = v.text;
  $("prompt").value = v.text;
  z.vorlage = v.name;
  z.vorlagenOffen = false;
  z.vorlagenFilter = "";
  zeichne();
}

/* Ein Auswahlfeld mit Filter, kein `<select>` und kein blosses Menue: das
 * `<select>` kann tippen und finden, aber keinen Papierkorb je Zeile; ein
 * Menue kann den Papierkorb, aber nicht das Tippen. Ein Feld, das filtert,
 * kann beides — und das Loeschen steht dort, wo der Eintrag steht.
 */
function zeichneVorlagen() {
  const st = t();
  const gewaehlt = z.vorlagen.find((v) => v.name === z.vorlage);
  $("vorlagen-anzeige").textContent = gewaehlt ? gewaehlt.name
    : (z.vorlagen.length ? st.tplWaehlen.replace("{}", String(z.vorlagen.length))
                         : st.tplLeer);
  $("knopf-vorlagen").setAttribute("aria-expanded", String(z.vorlagenOffen));
  const menu = $("vorlagen-menu");
  menu.hidden = !z.vorlagenOffen;
  const liste = $("vorlagen-liste");
  liste.replaceChildren();
  if (!z.vorlagenOffen) return;

  const suche = z.vorlagenFilter.trim().toLowerCase();
  const treffer = z.vorlagen.filter(
    (v) => !suche || v.name.toLowerCase().includes(suche));
  if (z.vorlagenKaputt) liste.append(el("div", "leer fehler-text", st.tplKaputt));
  if (!treffer.length) {
    liste.append(el("div", "leer", z.vorlagen.length ? st.tplNichts
                                                     : st.tplLeer));
    return;
  }
  for (const v of treffer) {
    const zeile = el("div", "zeile" + (v.name === z.vorlage ? " aktiv" : ""));
    const waehlen = el("button", "waehlen", v.name);
    waehlen.type = "button";
    // Name UND Inhalt im Tooltip. Wird die Spalte schmal, kuerzt das CSS den
    // Namen mit «…» — dann ist der Tooltip die einzige Stelle, an der noch
    // steht, welche Vorlage das ist.
    waehlen.title = v.name + "\n\n" + v.text.slice(0, 200);
    waehlen.addEventListener("click", (e) => {
      e.stopPropagation();
      vorlageNehmen(v);
    });
    const weg = el("button", "weg");
    weg.type = "button";
    weg.title = st.tplWegT;
    weg.setAttribute("aria-label", st.tplWegT + ": " + v.name);
    weg.classList.add("kreuz");
    weg.append(zeichenSinnbild("schliessen", KNOPFBILDER));
    zeile.classList.add("mit-kreuz");
    weg.addEventListener("click", (e) => {
      e.stopPropagation();
      vorlageLoeschen(v.name);
    });
    zeile.append(waehlen, weg);
    liste.append(zeile);
  }
  // Der reservierte Rollbalkenstreifen nur, wenn die Liste ihn braucht —
  // bei einer einzigen Vorlage stuende er sonst leer daneben. Gemessen wird
  // NACH dem Fuellen.
  liste.classList.toggle("rollend", liste.scrollHeight > liste.clientHeight);
}

function vorlagenAuf(offen) {
  z.vorlagenOffen = offen;
  z.vorlagenFilter = "";
  $("vorlagen-filter").value = "";
  suchStand($("vorlagen-filter"));
  zeichne();
  if (offen) {
    vorlagenMenuSetzen();
    fokusOhneSprung($("vorlagen-filter"));
  }
}

/* Das Vorlagenmenue liegt seit 2.1 frei ueber der Seite (`position: fixed`)
 * und wird an den Knopf gesetzt: rechtsbuendig darunter, bei Platzmangel
 * darueber, nie ueber den Fensterrand.
 */
function vorlagenMenuSetzen() {
  const menu = $("vorlagen-menu");
  const knopf = $("knopf-vorlagen");
  if (!menu || !knopf || menu.hidden) return;
  const k = knopf.getBoundingClientRect();
  menu.style.width = "";
  menu.style.minWidth = "";
  menu.style.maxWidth = "";
  // Nie breiter als das Fenster: eng gilt `width: 100%`, und bei
  // `position: fixed` ist das die ganze Fensterbreite, rechts abgeschnitten.
  let breite = Math.min(window.innerWidth - 16,
                        Math.max(k.width, menu.getBoundingClientRect().width));
  // Symmetrisch zur Karte: steht
  // das Menue links vor der Karte, endet es rechts gleich weit dahinter.
  // Vorher lief es bis an den Fensterrand.
  const karte = knopf.closest(".bereich");
  let festLinks = null;
  if (karte) {
    const kr = karte.getBoundingClientRect();
    const l0 = Math.max(8, Math.min(k.right - breite, window.innerWidth - breite - 8));
    if (kr.width > 0 && l0 < kr.left) {
      breite = Math.min(breite, kr.width + 2 * (kr.left - l0));
      festLinks = l0;
    }
  }
  menu.style.width = breite + "px";
  // Eng setzt das CSS `min-width: 100%`, und das schlaegt `width`: beide
  // Grenzen mit, sonst bliebe es so breit wie das Fenster.
  menu.style.minWidth = breite + "px";
  menu.style.maxWidth = breite + "px";
  const hoehe = menu.getBoundingClientRect().height;
  const links = festLinks ?? Math.max(8, Math.min(k.right - breite, window.innerWidth - breite - 8));
  let oben = k.bottom + 4;
  if (oben + hoehe > window.innerHeight - 8 && k.top - 4 - hoehe >= 8) {
    oben = k.top - 4 - hoehe;
  }
  menu.style.left = links + "px";
  menu.style.top = oben + "px";
}

/* -- Schnittstelle fuer andere Programme (seit 2.10.0, S11) ---------------
 *
 * Einschalten und «Neuer Schluessel» holen einen Schluessel vom Dienst. Er
 * steht danach EINMAL im Dialog, zum Kopieren, und sonst nirgends: nicht in
 * `z`, nicht im Speicher des Browsers. Der Dienst kennt nur seinen
 * Fingerabdruck. Wer ihn verliert, holt einen neuen; der alte gilt dann
 * nicht mehr.
 */
function beschrifteSchnittstelle(s) {
  $("einst-schnittstelle-titel").textContent = s.schnittstelleT;
  $("einst-schnittstelle-hilfe").textContent = s.schnittstelleH;
  $("schnittstelle-wort").textContent = s.schnittstelleWort;
  $("schluessel-kopieren-text").textContent = s.schluesselKopieren;
  $("schluessel-neu-text").textContent = s.schluesselNeu;
  $("schnittstelle-einmal").textContent = s.schluesselEinmal;
}

function schluesselZeigen(schluessel) {
  $("schnittstelle-schluessel").textContent = schluessel || "";
  $("schnittstelle-schluesselzeile").hidden = !schluessel;
  $("schnittstelle-einmal").hidden = !schluessel;
}

async function schnittstelleSetzen(an) {
  const befund = $("schnittstelle-befund");
  befund.className = "einst-befund";
  befund.textContent = "";
  try {
    const a = await fetch("/api/schnittstelle", { method: an ? "POST" : "DELETE" });
    const d = await a.json().catch(() => ({}));
    if (!a.ok) throw serverFehler(d, a.status);
    z.schnittstelleAn = d.schnittstelle_an === true;
    schluesselZeigen(an ? d.schluessel : "");
  } catch (e) {
    befund.className = "einst-befund schlecht";
    befund.textContent = fehlerText(e);
  }
  zeichne();
}

async function schluesselKopieren() {
  const befund = $("schnittstelle-befund");
  try {
    await navigator.clipboard.writeText($("schnittstelle-schluessel").textContent);
    befund.className = "einst-befund gut";
    befund.textContent = t().schluesselKopiert;
  } catch (e) {
    befund.className = "einst-befund schlecht";
    befund.textContent = t().schluesselNichtKopiert;
  }
}

export { adresseGeaendert, antwortEinfuegen, antwortUebernehmen, befundeLeeren, befundFuer,
  beschrifteRegeln, beschrifteSchnittstelle, dialogVonOben, dienstAlphabetisch, dienstJetzt,
  einstellungenAbbrechen, einstellungenOeffnen, einstellungenSchliessen, einstFiltern,
  einstMomentaufnahme, feldMarkieren, gesendeteDienste, GROESSEN, kannNeuStarten,
  ladeEinstellungen, ladeVorlagen, ladeVorlieben, merkeFenster, merkeSprache,
  regelnSchalterZeigen, schluesselKopieren, schnittstelleSetzen, schriftAnwenden, SCHRIFTEN,
  sichereEinstellungen, THEMEN, vorlagenAuf, vorlageNehmen, vorlagenMenuSetzen, vorlageSpeichern,
  zeichneDienstliste, zeichnePruefknopf, zeichneVorlagen };
