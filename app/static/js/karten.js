/* MASCHERA, Oberflaeche: Die Karten zeichnen.
 *
 * Vokabular, Hinweise, Beschriftung, der ausgehende und der fertige Text.
 */

"use strict";

import { $, el, farbe, GRUPPE_VON, hinweisSchluessel, hinweisText, meldungenNeuSetzen, t,
        TAG_GRUPPEN, typOf, vorgaben, z } from "./grund.js";
import { KNOPFBILDER, MENUEBILDER, zeichenSinnbild } from "./sinnbilder.js";
import { handlungEntfernen, istPflicht, zeichneKontext } from "./kontext.js";
import { maskiertSetzen, platzhalter } from "./maskentext.js";
import { beschrifteRegeln, beschrifteSchnittstelle, zeichnePruefknopf } from "./einstellungen.js";
import { auchLokal } from "./menue.js";
import { knopfTitelSetzen } from "./ansicht.js";
import { zeichneEinpflegenZeile } from "./verbinde.js";
import { grossKnoepfeZeichnen } from "./grosskachel.js";
import { zeichneRueckgaengig } from "./vokabular.js";
import { suchStand, zeichneAnleitung, zeichneWillkommen } from "./start.js";

/* --- Spalte 2: Listen --------------------------------------------------- */

/* Platzhalter wie Menschen sie zaehlen: Typ nach Alphabet, dann die Zahl. */
function phVergleich(a, b) {
  return String(a).localeCompare(String(b), "de", { numeric: true });
}

function zeichneVokabular() {
  const s = t();
  const w = (z.antwort && z.antwort.woerterbuch) || {};
  const schluessel = Object.keys(w);

  // FILTER NACH GRUPPE (seit 2.0, Entwurf des UX-Architekten) statt einer
  // Plakette je Tag: «Alle» und je Gruppe ein Knopf mit Anzahl. Gezaehlt
  // werden die EINTRAEGE des Vokabulars, nicht die Fundstellen — der Filter
  // wirkt auf die Tabelle darunter.
  const jeGruppe = {};
  for (const ph of schluessel) {
    const g = GRUPPE_VON[typOf(ph)] || "rest";
    jeGruppe[g] = (jeGruppe[g] || 0) + 1;
  }
  if (z.vokFilter !== "alle" && !jeGruppe[z.vokFilter]) z.vokFilter = "alle";
  const leg = $("legende");
  leg.replaceChildren();
  const filterKnopf = (key, wort, n, probe) => {
    const b = el("button", "chip");
    b.type = "button";
    b.setAttribute("aria-pressed", String(z.vokFilter === key));
    const punkt = el("i");
    if (probe) punkt.style.background = farbe(probe)[2];
    b.append(punkt, document.createTextNode(wort + " "), el("b", null, String(n)));
    b.addEventListener("click", () => { z.vokFilter = key; zeichneVokabular(); });
    leg.append(b);
  };
  if (schluessel.length) {
    filterKnopf("alle", s.vokAlle, schluessel.length, null);
    for (const g of Object.keys(TAG_GRUPPEN).concat(["rest"])) {
      if (!jeGruppe[g]) continue;
      filterKnopf(g, (s.gruppen || {})[g] || g, jeGruppe[g],
                  (TAG_GRUPPEN[g] || [])[0]);
    }
  }
  // Die Suche erst ab elf Eintraegen. Bei einer Handvoll ist sie nur ein Feld mehr.
  const lang = schluessel.length > 10;
  $("vok-suche").classList.toggle("suchweg", !lang);
  const vh = $("vok-suche").parentElement;
  if (vh && vh.classList && vh.classList.contains("suchhuelle")) {
    vh.classList.toggle("suchweg", !lang);
  }
  $("vok-suche").placeholder = s.suchen;
  $("vok-suche").setAttribute("aria-label", s.suchen);
  if (!lang && z.vokSuche) {
    z.vokSuche = ""; $("vok-suche").value = ""; suchStand($("vok-suche"));
  }
  const suche = z.vokSuche.trim().toLowerCase();
  const ziel = $("vokabular-inhalt");
  ziel.replaceChildren();
  if (!schluessel.length) {
    ziel.append(el("p", "vokabular-leer",
      s.keinVokabular));
    return;
  }

  const tab = el("table", "vokabular");
  const kopf = el("tr");
  // Die vierte Spalte ohne sichtbare Ueberschrift: das spart Breite fuer den
  // Originalwert. Vorgelesen wird sie trotzdem, und das
  // Kreuz erklaert sich im Tooltip.
  const wegKopf = el("th", "vok-weg-kopf");
  wegKopf.setAttribute("aria-label", s.entfernen);
  kopf.append(el("th", null, s.spalteId), el("th", null, s.spalteWert),
              el("th", "vok-typ", s.spalteTyp), wegKopf);
  const thead = el("thead"); thead.append(kopf);
  const tbody = el("tbody");

  const spanZu = {};
  for (const sp of ((z.antwort && z.antwort.spans) || [])) {
    if (sp.platzhalter && !spanZu[sp.platzhalter]) spanZu[sp.platzhalter] = sp;
  }

  // Sortiert nach Platzhalter, nicht nach Fundreihenfolge — sonst springt
  // die Tabelle bei jedem Lauf, und man sucht Zeilen statt sie zu lesen.
  let treffer = 0;
  // Natuerlich sortiert: `_2` vor `_10`. Als Text
  // stand `DATE_10` vor `DATE_1`.
  for (const ph of schluessel.sort(phVergleich)) {
    const typ = typOf(ph);
    if (z.vokFilter !== "alle" && (GRUPPE_VON[typ] || "rest") !== z.vokFilter) continue;
    // Gesucht wird in Platzhalter, Originalwert und Typ.
    if (suche && !(ph + " " + w[ph] + " " + typ).toLowerCase().includes(suche)) continue;
    treffer++;
    const tr = el("tr");

    // DIESELBE Plakette wie im Text von 02, aus derselben Funktion: Farbe,
    // Schrift, Groesse und die Umrandung nach Herkunft koennen so nicht
    // auseinanderlaufen.
    const td1 = el("td");
    const marke = platzhalter(ph, spanZu[ph]);
    marke.dataset.ohneWert = "1";
    td1.append(marke);

    // Der Originalwert ist aenderbar. Wer beim Zurueckwandeln einen anderen
    // Wert einsetzen will — etwa einen bewusst erfundenen —, soll das hier tun
    // koennen. Geaendert wird nur die Anzeigekopie; der Server bekommt das
    // Woerterbuch erst beim Zurueckwandeln zu sehen.
    const td2 = el("td");
    const feld = document.createElement("input");
    feld.value = w[ph];
    feld.spellcheck = false;
    // Ein Name fuer Bildschirmleser (Gegenpruefung Gemini G34): die Spalte
    // allein sagt nicht, zu welchem Platzhalter das Feld gehoert.
    feld.setAttribute("aria-label", ph + " · " + s.spalteWert);
    feld.addEventListener("change", (e) => {
      z.antwort.woerterbuch[ph] = e.target.value;
    });
    td2.append(feld);

    // Der Typ im selben Stil, eine Stufe kleiner (`.ph-typ`): nur Auskunft.
    // Gestapelt ausgeblendet (`.vok-typ`), dann steht er nur in der ID.
    const td3 = el("td", "vok-typ");
    const art = platzhalter(ph, spanZu[ph]);
    art.textContent = typ;
    art.classList.add("ph-typ");
    art.dataset.ohneWert = "1";
    td3.append(art);

    // Entfernen von HIER aus, nicht nur ueber das Klappmenue in 02: bei einem
    // grossen Dokument mit viel Uebermaskierung ist die Tabelle der Ort, an
    // dem man sie sieht. Derselbe Weg wie «Maske entfernen» — der Platzhalter
    // verschwindet im GANZEN Dokument, der Originalwert steht wieder da.
    // Ohne Rueckfrage (Entscheid 16.10.2026): gesendet wird erst, wenn in 03
    // von Hand kopiert wird, und ein Fehlklick ist im Text sichtbar.
    const td4 = el("td");
    const weg = el("button", "imfeld nurbild loeschen vok-weg");
    weg.type = "button";
    weg.title = s.vokWeg.replace("{}", ph);
    weg.setAttribute("aria-label", ph + " · " + s.entfernen);
    weg.append(zeichenSinnbild("schliessen", KNOPFBILDER));
    // Ueber denselben Weg wie das Kontextmenue: bei besonders
    // schuetzenswerten Daten mit Rueckfrage (Gegenpruefung 28.11.2026).
    if (istPflicht(ph)) {
      weg.disabled = true;
      weg.title = t().pflichtHinweis;
    }
    weg.addEventListener("click", () => { handlungEntfernen({ ph: ph }); });
    td4.append(weg);

    // Rechtsklick auf ID und Typ: dasselbe Menue wie
    // im maskierten Text, mit «Typ ändern» und «Maske entfernen».
    for (const zelle of [marke, art]) {
      zelle.addEventListener("contextmenu", (e) => {
        e.preventDefault();
        zeichneKontext(e.clientX, e.clientY,
                       { ph: ph, quelle: (spanZu[ph] || {}).quelle });
      });
    }

    tr.append(td1, td2, td3, td4);
    tbody.append(tr);
  }
  tab.append(thead, tbody);
  ziel.append(tab);
  if (suche && !treffer) ziel.append(el("p", "vokabular-leer", s.keinTreffer));
}

function zeichneHinweise() {
  const ziel = $("hinweise");
  ziel.replaceChildren();
  const hs = (z.antwort && z.antwort.hinweise) || [];
  // Warnungen behalten ihre eigene Zeile. Die ruhigen Meldungen stehen auf
  // einer Zeile zusammen; ein roter Warnsatz zwischen Trennpunkten ginge dabei
  // unter.
  //
  // Der eigene Hinweis steht vor denen des Servers: er betrifft den Zustand
  // hier, nicht den letzten Lauf.
  if (z.vokMeldung) {
    ziel.append(el("p", "hinweis warnhinweis", z.vokMeldung));
  }
  zeichneRueckgaengig(ziel);
  // Auch im Vokabular, wenn es den Text verdeckt: auf dem Handy im eigenen
  // Reiter, am Desktop vergroessert. Sonst blendet das CSS die Zeile dort aus.
  $("hinweise-vok").replaceChildren();
  zeichneRueckgaengig($("hinweise-vok"));
  // Der Dialog zeigt NUR, was entstand, waehrend er offen war — siehe
  // meldeVok(). Eine Meldung aus Bereich 03 oder 05 («Vorlage gespeichert»)
  // hat dort nichts verloren.
  //
  // `textContent`, nicht `hidden`: ein leerer Absatz nimmt keinen Platz, und
  // `hidden` haette die `display`-Falle aus Punkt 64 geoeffnet.
  $("einst-meldung").textContent = z.einstMeldung || "";

  const ruhig = [];
  for (const h of hs) {
    // Der Balken traegt den Satz schon; zweimal wird er zur Tapete.
    // Gefragt wird nach dem SCHLUESSEL, nicht nach dem Satzanfang.
    if (z.zustand && z.zustand.ohne_modell
        && hinweisSchluessel(h) === "ohne_modell") {
      continue;
    }
    ruhig.push(hinweisText(h));
  }
  // Die gemessene Dauer steht seit 2.1 im Kopf von 02, nicht mehr hier.
  // Die uebrigen ruhigen Hinweise stehen hinter dem Info-Zeichen im Kopf
  // und klappen auf Klick unter dem Kopf auf. Warnungen oben bleiben immer sichtbar.
  // Das Trennzeichen ist `·` — dasselbe wie im Untertitel der Kopfzeile und
  // in der Fusszeile.
  const info = $("hinweise-info");
  info.classList.toggle("da", ruhig.length > 0);
  info.setAttribute("aria-expanded", String(!!z.hinweiseAuf));
  info.classList.toggle("aktiv", !!z.hinweiseAuf);
  if (ruhig.length && z.hinweiseAuf) {
    const zeile = ruhig.join(" · ");
    const p = el("p", "hinweis hinweiszeile");
    // Im Hinweis zu den Vorlieben traegt das Wort «Klartext» denselben
    // hellgrauen Rahmen wie die Stellen im Text darueber: so erklaert die
    // Zeile, was der Rahmen bedeutet.
    const wort = t().klartextWort;
    const i = hs.some((h) => hinweisSchluessel(h) === "vorlieben") && wort
      ? zeile.indexOf(wort) : -1;
    if (i < 0) {
      p.textContent = zeile;
    } else {
      p.append(document.createTextNode(zeile.slice(0, i)),
               el("span", "klartext-stelle", wort),
               document.createTextNode(zeile.slice(i + wort.length)));
    }
    ziel.append(p);
  }
}

/* --- Zeichnen ----------------------------------------------------------- */

function zeichneBeschriftung() {
  const s = t();
  document.documentElement.lang = z.sprache;
  meldungenNeuSetzen();
  $("sprung").textContent = s.sprung;
  $("titel-01").textContent = s.orig;
  $("titel-02").textContent = s.masked;
  $("titel-05").textContent = s.fertig;
  $("titel-03").textContent = s.prompt;
  $("titel-04").textContent = s.antwort;
  $("titel-vokabular").textContent = s.vokabular;
  // Kurz am Knopf, genau im Tooltip, wie in den
  // anderen Fuessen.
  $("vok-herunter-text").textContent = s.herunterladen;
  $("vok-hoch-text").textContent = s.hochladen;
  for (const [kid, satz] of [["knopf-vok-herunter", s.vokHerunter],
                             ["knopf-vok-hoch", s.vokHoch]]) {
    $(kid).title = satz;
    $(kid).setAttribute("aria-label", satz);
    $(kid).setAttribute("data-autotitel", "0");
  }
  $("vorlagen-filter").placeholder = s.tplSuchen;
  $("vorlagen-filter").setAttribute("aria-label", s.tplSuchen);
  $("vorlage-sichern-text").textContent = s.spalteSichern;
  // Der Tooltip sagt, was der Knopf tut, und warnt: wird die Spalte eng,
  // bleibt nur das Zeichen. Seit 3.0.0 kurz:
  // «auf der Platte» sagte nicht, welche, und «Speichern» stand doppelt.
  $("knopf-vorlage-sichern").title = s.tplWarnung;
  $("spruch").textContent = s.spruch;
  // Auf einem Server waere «100% lokal» falsch: dort steht, was dort gilt. `lokal` meldet `/api/zustand`.
  const lokal = auchLokal();
  $("lokalzeiger").textContent = lokal ? s.hundert : s.hundertS;
  $("lokalpille").title = lokal ? "" : s.hundertST;
  // Kurz und einzeilig im Feld, die Formate im Tooltip.
  $("ablage-text").textContent = s.dropN;
  $("ablage-gross-text").textContent = s.dropGross;
  if (!$("willkommen").hidden) zeichneWillkommen(0);
  if (!$("anleitung").hidden) zeichneAnleitung(0);
  $("ablage").title = s.dropT;
  // Zuletzt: erst stehen alle Beschriftungen, dann werden daraus die
  // Tooltips. Vorher gerufen traege der Tooltip die Sprache von vorhin.
  knopfTitelSetzen();
  $("leer-05").textContent = s.leer05;
  $("start-lage").textContent = s.laden;
  // Der Untertitel des Startbildschirms kommt aus `spruch1` und `spruch2`,
  // viersprachig. `el("br")` statt eines festen `<br>` im HTML: die zwei Saetze
  // sind zwei Schluessel.
  $("start-spruch").replaceChildren(
    document.createTextNode(s.spruch1), el("br"),
    document.createTextNode(s.spruch2));
  $("knopf-einstellungen").title = s.einst;
  $("neu-text").textContent = s.neu;
  $("neu-oben-text").textContent = s.neu; $("neu-unten-text").textContent = s.neuBeginnen;
  $("beispiel-text").textContent = s.beispiel;
  $("maskieren-text").textContent = z.laeuft ? s.laeuft : s.run;
  $("kopieren-text").textContent = s.kopieren;
  $("bearbeiten-text").textContent =
    z.bearbeiten ? s.bearbeitenFertig : s.bearbeiten;
  $("maskiert-feld").placeholder = s.bearbeitenHilfe;
  $("kopieren-orig-text").textContent = s.kopieren;
  // In Stuecke zerlegt, damit die Zeile nur ZWISCHEN den Aussagen bricht
  // und nie mitten in einer.
  //
  // EIN Schluessel bleibt es trotzdem. Die Zerlegung ist ABGELEITET (am « · »,
  // dem Trenner im Satz selbst) und nicht abgeschrieben: drei Schluessel je
  // Sprache waeren zwoelf Stellen fuer einen Satz.
  //
  // Ueber `createElement`, nicht `innerHTML` — die Regel kennt keine Ausnahme,
  // auch nicht fuer eigenen Text.
  const fussTeile = s.fussLinks.split(" · ");
  $("fuss-links").replaceChildren(...fussTeile.map((teil, i) =>
    el("span", "fuss-teil",
       // Ein geschuetztes Leerzeichen nach dem Punkt: das gewoehnliche am
       // Ende eines `inline-block` faellt weg, und es stand «MASCHERA
       // ·Verarbeitung» da (gesehen 20.10.2026).
       i < fussTeile.length - 1 ? teil + " ·\u00a0" : teil)));
  $("uebernahme-text").textContent = s.uebernahme; $("uebernahme-kurz").textContent = s.uebernahmeKurz;
  $("herunter-mask-text").textContent = s.textHerunter; $("reiter-text-wort").textContent = s.reiterText;
  $("reiter-vok-wort").textContent = s.vokabular;
  $("titel-02-gestapelt").textContent = $("titel-vok-gestapelt").textContent = s.maskierterText;
  $("herunter-final-text").textContent = s.herunterladen; $("einfuegen-antwort-text").textContent = s.einfuegen;
  $("datei-antwort-text").textContent = s.dateiKnopf;
  // Seit 2.1 stehen diese Knoepfe im Fuss, oft nur als Zeichen. Der Tooltip
  // sagt deshalb genau, WAS kopiert, geleert oder heruntergeladen wird. Nach `knopfTitelSetzen()`, damit er gewinnt.
  for (const [kid, wort] of Object.entries(s.knopfTipps || {})) {
    const k = $(kid);
    if (!k) continue;
    k.title = wort;
    k.setAttribute("aria-label", wort);
    k.setAttribute("data-autotitel", "0");
  }
  $("final-kopieren-text").textContent = s.finalKopieren;
  for (const id of ["leeren-orig-text", "leeren-final-text",
                    "leeren-antwort-text"]) {
    $(id).textContent = s.leerenA;
  }
  $("leeren-prompt-text").textContent = s.spalteLeeren;
  $("titel-hinaus").textContent = s.hinausT;
  $("titel-prompt").textContent = s.promptT;
  grossKnoepfeZeichnen();
  $("hinweise-info").title = s.hinweiseInfo;
  $("hinweise-info").setAttribute("aria-label", s.hinweiseInfo);
  // Bereich 01: auch der Platzhalter eines Textfelds wird uebersetzt. Punkt
  // 60 prueft den Text von Elementen UND ihre Platzhalter-Attribute.
  $("orig").placeholder = s.origPlatz;
  $("prompt").placeholder = s.promptPlatz;
  $("kopieren-prompt-text").textContent = s.spalteKopieren;
  $("einst-titel").textContent = s.einstT;
  $("einst-suche").placeholder = s.suchen;
  $("sprachwahl").setAttribute("aria-label", s.spracheW);
  $("einst-suche").setAttribute("aria-label", s.suchen);
  // Die Zeichen an den nachgeruesteten Knoepfen. Sie kommen hierher und
  // nicht ins HTML, weil `KNOPFBILDER` die eine Quelle ist. Gesetzt wird
  // EINMAL: `zeichneBeschriftung()` laeuft bei jedem Sprachwechsel, und ein
  // zweiter Aufruf haengte ein zweites Zeichen an.
  for (const [kennung, bild] of [["knopf-regeln-speichern", "speichern"],
                                 ["knopf-dienst-neu", "hinzufuegen"],
                                 ["knopf-schluessel-kopieren", "kopieren"],
                                 ["knopf-schluessel-neu", "neustart"],
                                 ["knopf-dienste-vorgabe", "neustart"],
                                 ["knopf-seite-zu", "schliessen"],
                                 ["knopf-einst-abbrechen", "schliessen"]]) {
    const k = $(kennung);
    if (!k.querySelector("svg")) {
      k.prepend(zeichenSinnbild(bild, KNOPFBILDER));
    }
  }
  $("einst-zu-text").textContent = s.einstZu;
  // Zwei Stuecke, damit der Knopf eine mittlere Stufe hat: eng zeigt er
  // Zeichen + «Speichern», ganz eng nur noch das Zeichen. Ein Satz, den man
  // an beliebiger Stelle zerschneidet, braeche in einer Sprache mit anderer
  // Wortstellung falsch — deshalb zwei Schluessel und nicht ein `split()`.
  $("einst-zu-rest").textContent = s.einstZuRest;
  $("einst-abbrechen-text").textContent = s.einstAbbrechen;
  // Ganz schmal zeigen beide nur ihr Zeichen; der Name bleibt.
  $("knopf-einst-abbrechen").setAttribute("aria-label", s.einstAbbrechen);
  $("knopf-einst-zu").setAttribute("aria-label", $("knopf-einst-zu").textContent.replace(/\s+/g, " ").trim());
  $("schritte").setAttribute("aria-label", s.ablauf); $("ansicht-maske-text").textContent = s.ansichtMaske; $("ansicht-ki-text").textContent = s.ansichtKi;
  $("einst-darstellung-titel").textContent = s.darstellungT;
  $("einst-thema-hilfe").textContent = s.themaH;
  $("einst-thema-etikett").textContent = s.themaEtikett;
  // Der TEXT in den Span, das Zeichen davor — und nur einmal. Wer den
  // ganzen Knopf beschriebe, wuerfe das Zeichen bei jedem Sprachwechsel weg.
  //
  // Die Kennungen AUSGESCHRIEBEN und nicht zusammengesetzt: Punkt 60 und
  // Punkt 75 lesen den Quelltext und finden `"thema-" + stufe + "-text"`
  // nicht. Eine Wache, die den Quelltext liest, sieht nur, was auch
  // geschrieben steht.
  for (const [stufe, knopf, kennung, wort] of [
        ["automatisch", "thema-automatisch", "thema-automatisch-text",
         s.themaAuto],
        ["hell", "thema-hell", "thema-hell-text", s.themaHell],
        ["dunkel", "thema-dunkel", "thema-dunkel-text", s.themaDunkel]]) {
    const k = $(knopf);
    $(kennung).textContent = wort;
    if (!k.querySelector("svg")) {
      k.prepend(zeichenSinnbild(stufe, KNOPFBILDER));
    }
    k.title = wort;
  }
  $("einst-schrift-titel").textContent = s.schriftT;
  $("einst-schrift-hilfe").textContent = s.schriftH;
  $("einst-schriftart-etikett").textContent = s.schriftart;
  $("einst-schriftgroesse-etikett").textContent = s.schriftgroesse;
  $("einst-vorschau-etikett").textContent = s.vorschauE;
  $("einst-schriftprobe").textContent = s.schriftprobe;
  // Die Eintraege der Schriftwahl wechseln die Sprache mit. «IBM Plex» bleibt,
  // wie es ist: der Name der Hausschrift, in jeder Sprache derselbe.
  $("schriftart-serif").textContent = s.schriftSerif;
  $("schriftart-mono").textContent = s.schriftMono;
  $("einst-allgemein-titel").textContent = s.allgemeinT;
  $("einst-server-titel").textContent = s.serverT;
  $("einst-server-hilfe").textContent = s.serverH;
  $("einst-adresse-etikett").textContent = s.adresse;
  $("einst-port-etikett").textContent = s.port;
  zeichnePruefknopf();
  $("einst-dienste-titel").textContent = s.diensteT;
  $("einst-dienste-hilfe").textContent = s.diensteH;
  $("dienst-neu-text").textContent = s.hinzu;
  $("dienste-vorgabe-text").textContent = s.vorgabenZurueck;
  // `schliessen` und nicht `einstZu`: der Einstellungsdialog sagt
  // «Speichern & Schliessen», weil er speichert; ein Einseiter hat nichts zu
  // speichern.
  $("seite-zu-text").textContent = s.schliessen;
  $("fenster-wort").textContent = s.fensterWort;
  $("tray-wort").textContent = s.trayWort;
  $("widget-wort").textContent = s.widgetWort;
  beschrifteSchnittstelle(s);
  $("einst-fenster-hilfe").textContent = s.fensterHilfe;
  beschrifteRegeln(s);
  $("einpflegen04-text").textContent = s.einpflegen04;
  $("antwort04").placeholder = s.antwortPlatz;
  $("einst-dienste-fest").textContent = s.dienstFest;
  zeichneVorgabeHinweis();
}

/* Der Hinweis der IT (seit 2.9.0) steht in Bereich 01 ueber dem
 * Warnbereich, also auch ueber der Warnung «ohne Modell». Neu gezeichnet bei jedem
 * Sprachwechsel: der Satz kommt je Sprache aus `vorgaben.json`, sonst
 * englisch, sonst deutsch. Nur `textContent` und ein echter Verweis; die
 * Adresse hat der Server auf `https` geprueft.
 */
function zeichneVorgabeHinweis() {
  const b = $("vorgabe-hinweis");
  b.replaceChildren();
  const v = vorgaben();
  const h = v.hinweis || {};
  const satz = h[z.sprache] || h.en || h.de || Object.values(h)[0] || "";
  b.hidden = !satz;
  if (!satz) return;
  b.append(zeichenSinnbild("notiz", MENUEBILDER));
  const text = el("p", null);
  text.append(el("strong", null, t().vorgabeIt), document.createTextNode(" " + satz));
  if (v.hinweis_link) {
    const a = el("a", null, t().vorgabeMehr);
    a.href = v.hinweis_link;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    text.append(document.createTextNode(" "), a);
  }
  b.append(text);
}

/* Was hinausgeht, wird hier gebaut und angezeigt — nicht erst beim
 * Kopieren. Die Leckrate ist nicht null; deshalb muss der ausgehende Text
 * sichtbar sein, BEVOR er die Zwischenablage erreicht. Das ist der ganze
 * Grund, warum es diesen Bereich gibt.
 *
 * Und er fuellt sich NICHT von selbst: es braucht den Klick auf «Uebernahme
 * in Prompt». Wer nicht uebernommen hat, kopiert auch nichts vom Dokument —
 * `ausgehend` traegt dann nur den Prompt.
 */
function uebernommenerText() {
  return (z.uebernommen && z.antwort && z.antwort.maskiert) || "";
}

function ausgehend() {
  const anhang = uebernommenerText();
  if (!anhang) return z.prompt || "";
  return (z.prompt ? z.prompt + "\n\n" : "")
       + "———— " + t().trenner + " ————\n" + anhang;
}

function zeichneHinaus() {
  const s = t();
  $("b03").classList.toggle("vorschau-zu", !z.hinausAuf);
  $("hinaus-klappe").setAttribute("aria-expanded", String(!!z.hinausAuf));
  const zeichen03 = $("uebernahme-zeichen");
  // Leer: blasser Balken mit leerem Kreis. Nach der Uebernahme dreht es
  // kurz, dann steht ein schwarzer Haken und der Balken ist voll gesetzt.
  $("hinaus-klappe").classList.toggle("leer", !z.uebernommen);
  zeichen03.classList.toggle("dreht", z.uebernahmeLaeuft);
  zeichen03.classList.toggle("fertig", z.uebernommen && !z.uebernahmeLaeuft);
  // Was die Uebernahme bedeutet, steht im Balken selbst: der Text in 03 ist keine Kopie, er folgt 02.
  // Lang und kurz nebeneinander; welche steht, entscheidet die Breite des
  // Balkens (Container-Abfrage im CSS), nicht die des Fensters. Schmal brach
  // die lange Zeile um und schob den Pfeil aus dem Balken.
  $("hinaus-unter").replaceChildren(...(z.uebernommen
    ? [el("span", "unter-lang", s.hinausFolgt), el("span", "unter-kurz", s.hinausFolgtKurz),
       el("span", "unter-knapp", s.hinausFolgtKnapp)]
    : []));
  const ziel = $("hinaus");
  ziel.replaceChildren();
  const anhang = uebernommenerText();
  if (!z.prompt && !anhang) {
    ziel.classList.add("istleer");
    ziel.append(document.createTextNode(s.hinausLeer));
    return;
  }
  ziel.classList.remove("istleer");
  if (z.prompt) ziel.append(document.createTextNode(z.prompt));
  if (anhang) {
    ziel.append(el("span", "trenner", "———— " + s.trenner + " ————"));
    const teil = el("span", "anhang");
    maskiertSetzen(teil, anhang, (z.antwort && z.antwort.spans) || []);
    ziel.append(teil);
  }
  // Keine Zeichenzahl mehr hinter dem Titel.
}

/* Was NICHT zurueckgewandelt werden konnte, ist der wichtigste Teil der
 * Antwort. Sprachmodelle schreiben Platzhalter um — aus `[FULLNAME_1]` wird
 * `**[FULLNAME_1]**` oder `[Fullname_1]`. Der Server ersetzt das bewusst
 * nicht still, weil er sonst etwas einsetzte, das so nie vergeben wurde. Er
 * meldet es, und was er meldet, muss man SEHEN — sonst verschickt jemand
 * einen Brief, in dem `[FULLNAME_1]` steht.
 */
function zeichneOffen() {
  const s = t();
  const ziel = $("offen05");
  const gut = $("gut05");
  ziel.replaceChildren();
  gut.replaceChildren();
  if (!z.final) return;

  const fehlend = z.final.nicht_gefunden || [];
  // Geschlossen gilt fuer DIESEN Befund: `z.offenZu` haelt das Ergebnis, zu
  // dem das Kreuz geklickt wurde. Ein neues «Vokabular einpflegen» bringt
  // ein neues Ergebnis und damit den Banner wieder (Entscheid 18.10.2026).
  if (fehlend.length && z.offenZu !== z.final) {
    const kasten = el("div", "offen mit-kreuz");
    const zu = el("button", "offen-zu kreuz");
    zu.type = "button";
    zu.title = s.schliessen;
    zu.setAttribute("aria-label", s.schliessen);
    zu.append(zeichenSinnbild("schliessen", KNOPFBILDER));
    zu.addEventListener("click", () => { z.offenZu = z.final; zeichneOffen(); });
    kasten.append(zu);
    kasten.append(el("strong", null,
      s.offenText.replace("{}", String(fehlend.length))));
    const liste = el("div", "liste");
    for (const ph of fehlend) liste.append(el("span", null, ph));
    kasten.append(liste);
    // Die Hinweise des Servers nennen den wahrscheinlichen Grund —
    // meist eine abweichende Schreibweise.
    for (const h of (z.final.hinweise || [])) {
      kasten.append(el("p", "hinweis", hinweisText(h)));
    }
    ziel.append(kasten);
  } else if (z.final.ersetzt) {
    gut.textContent = s.gutText.replace("{}", String(z.final.ersetzt));
  }
}

/* Was in Bereich 05 WIRKLICH steht. Das ist ein Textfeld, und der Anwender
 * darf darin tippen — gefragt ist also der Feldinhalt und nicht die Fassung,
 * die der Server geschickt hat.
 */
function finalText() {
  const f = $("final");
  return f && !f.hidden ? f.value : (z.final && z.final.text) || "";
}

function zeichneFinal() {
  zeichneOffen();
  zeichneEinpflegenZeile();
  const hat = !!(z.final && z.final.text);
  $("leer-05").hidden = hat;
  $("final").hidden = !hat;
  const s = t();
  if (hat) {
    // NUR schreiben, wenn sich das Ergebnis wirklich geaendert hat. Bereich 05
    // ist ein Textfeld, und `zeichne` laeuft bei jeder Kleinigkeit; ein
    // bedingungsloses Setzen ueberschriebe die Bearbeitung des Anwenders und
    // wuerfe die Einfuegemarke ans Ende.
    //
    // Verglichen wird mit dem, was ZULETZT GESCHRIEBEN wurde — nicht mit dem,
    // was im Feld steht. Sonst kaeme ein zweites Einpflegen nie an, und
    // Bereich 05 zeigte weiter das alte Ergebnis. Ein veralteter fertiger Text,
    // der aussieht wie der neue, ist schlimmer als ein Knopf, der sichtbar
    // nichts tut — man kopiert ihn und merkt es nicht.
    if (z.final.text !== z.finalBearbeitet) {
      $("final").value = z.final.text;
      z.finalBearbeitet = z.final.text;
    }
    $("zahl-05").textContent = s.zeichenN($("final").value.length);
  } else {
    $("final").value = "";
    z.finalBearbeitet = null;
    $("zahl-05").textContent = s.zeichenN(0);
  }
  // Der Papierkorb gehoert hierher, hinter die Zuweisung — nicht nach
  // `zeichne()`. Dort laese er den ALTEN Feldinhalt, und der Knopf kaeme erst
  // beim naechsten Zeichnen. Die Anzeige darf nicht aus dem DOM lesen, was
  // derselbe Durchgang erst schreibt.
  $("knopf-leeren-final").disabled = !hat;
}

export { ausgehend, finalText, zeichneBeschriftung, zeichneFinal, zeichneHinaus, zeichneHinweise,
        zeichneVokabular };
