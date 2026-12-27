/* MASCHERA, Oberflaeche: Das Burgermenue: Seiten, Fehler melden, Versionshinweise, Dienstmenue.
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`.
 */

"use strict";

import "../seiten.js";
import { I18N } from "./texte.js";
import { $, el, fehlerText, fokusZurueck, maskeAdresse, serverFehler, t, vorgaben,
        z } from "./grund.js";
import { MENUEBILDER, zeichenSinnbild } from "./sinnbilder.js";
import { meldungMoeglich, testMeldungZeigen } from "./meldung.js";
import { dialogVonOben, dienstAlphabetisch, sichereEinstellungen } from "./einstellungen.js";
import { zeichne } from "./ansicht.js";
import { dokumentHerunter } from "./lauf.js";
import { anleitungZeigen, tagsMerken, willkommenZeigen } from "./start.js";

/* ========================================================================
 * Das Burgermenue
 *
 * Die ADRESSEN stehen in `app/static/adressen.json` und nur dort. Wer eine
 * aendert, aendert eine Zeile in einer Datei und fasst keinen Code an.
 *
 * Die BESCHRIFTUNGEN stehen nicht dort, sondern in `TEXTE` — vier Sprachen.
 *
 * Die Datei kommt vom EIGENEN Server, wie `maske.svg`. Das ist kein
 * Nachladen von aussen.
 * ====================================================================
 */

async function ladeAdressen() {
  try {
    const a = await fetch("adressen.json");
    if (!a.ok) throw serverFehler({}, a.status);
    const d = await a.json();
    z.adressen = Array.isArray(d.eintraege) ? d.eintraege : [];
  } catch (e) {
    // ⚠️ Kein lautes Scheitern: ein fehlendes Menue ist aergerlich, aber
    // es haelt niemanden vom Maskieren ab. Der Knopf verschwindet dann.
    z.adressen = [];
  }
}

/* Im eigenen Fenster laeuft die Oberflaeche unter pywebview, und das
 * setzt `window.pywebview`. Nur dort ergibt «Im Browser oeffnen» einen
 * Sinn — im Browser waere es ein Knopf, der die Seite noch einmal
 * daneben aufmacht. */
/* Laeuft die Erkennung auf dem Geraet des Browsers? Solange `/api/zustand`
 * nicht geantwortet hat, ja: dann liegt noch der Startbildschirm darueber. */
function auchLokal() {
  return !z.zustand || z.zustand.lokal !== false;
}

function imEigenenFenster() {
  return typeof window !== "undefined" && !!window.pywebview;
}

/* Ein Dienst wird als VERWEIS geoeffnet, wo `window.open` nicht verlaesslich
 * ist: im eigenen Fenster unter macOS und Windows. Unter Linux (Qt) und im
 * Browser geht `window.open`. */
function dienstUeberVerweis() {
  const plattform = typeof navigator !== "undefined"
    ? String(navigator.platform || "") : "";
  return imEigenenFenster() && !/linux/i.test(plattform);
}

/* Genau das, was ein Menue-Link ist: `<a target="_blank" rel="noopener …">`.
 * Die Anwendung oeffnet ihn selbst im Standardbrowser. Der Verweis wird
 * angelegt, angeklickt und wieder entfernt — alles in einem Zug, damit die
 * Nutzergeste noch gilt. */
function dienstOeffnenAlsVerweis(url) {
  const a = document.createElement("a");
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  a.style.display = "none";
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}

/* Das Symbol im Infobereich baut `app/fenster.py` unter Linux mit Qt und
 * unter Windows mit `pystray`. Unter macOS gibt es keines; ein Schalter
 * dafuer liesse sich bedienen und bewirkte nichts. */
function ablagefachMoeglich() {
  const plattform = typeof navigator !== "undefined"
    ? String(navigator.platform || "") : "";
  return imEigenenFenster() && /linux|win/i.test(plattform);
}

/* Hilfe und Impressum stehen in `seiten.js`. Die Begruendung steht dort
 * im Kopf.
 */
const SEITEN = globalThis.MASCHERA_SEITEN;

/* Ein Stueck Text in einen Knoten haengen — Zeichenkette oder Liste.
 *
 * `createTextNode` und `el()`, NIE `innerHTML`. Deshalb kommt die
 * Auszeichnung als Daten und nicht als Zeichen im Text: ein Zerleger fuer
 * `**fett**` haette am Ende doch Markup gebaut.
 */
/* `{mb}` kommt aus `/api/zustand` und steht NICHT im Text.
 *
 * Die Obergrenze ist `MAX_UPLOAD` in `app/serve.py`. Der Hilfetext NENNT
 * sie, er kennt sie nicht — sonst stuende nach dem naechsten Verschieben der
 * Grenze in der Hilfe etwas anderes als im Server.
 *
 * Faellt die Antwort aus, bleibt `{mb}` stehen statt einer erfundenen Zahl:
 * eine sichtbare Luecke ist besser als eine falsche Zusage.
 */
function seitenWert(text) {
  const mb = z.zustand && z.zustand.max_mb;
  return mb ? String(text).replace("{mb}", String(mb)) : String(text);
}

/* Platzhalter wie «[FULLNAME_1]» im Lesetext als kleine Marke, wie in der
 * App (Hilfe seit 3.0.0). Text und Marke ueber createElement. Ein «→» in
 * einem Menuepfad wird ein gezeichneter Pfeil: Pfeile sind in MASCHERA
 * immer Zeichnungen, nie Schriftzeichen. */
const PLATZHALTER_IM_TEXT = /\[[A-Z][A-Z0-9_]*_\d+\]|→/g;
const SEITENBILDER = { rechts: ["M5 12h14", "m12 5 7 7-7 7"] };
function textMitMarken(knoten, text) {
  let zuletzt = 0;
  for (const m of text.matchAll(PLATZHALTER_IM_TEXT)) {
    let marke;
    if (m[0] === "→") {
      marke = zeichenSinnbild("rechts", SEITENBILDER);
      marke.classList.add("seite-pfeil");
      marke.setAttribute("aria-label", "→");
    } else {
      marke = el("span", "seite-tag", m[0]);
    }
    knoten.append(document.createTextNode(text.slice(zuletzt, m.index)), marke);
    zuletzt = m.index + m[0].length;
  }
  knoten.append(document.createTextNode(text.slice(zuletzt)));
}

function textHinein(knoten, inhalt) {
  if (!Array.isArray(inhalt)) {
    knoten.textContent = "";
    textMitMarken(knoten, inhalt == null ? "" : seitenWert(inhalt));
    return knoten;
  }
  for (const stueck of inhalt) {
    if (Array.isArray(stueck)) {
      // ["b", "…"] — mehr Arten gibt es nicht, und mehr braucht es nicht.
      const fett = el(stueck[0]);
      textMitMarken(fett, seitenWert(stueck[1]));
      knoten.append(fett);
    } else {
      textMitMarken(knoten, seitenWert(stueck));
    }
  }
  return knoten;
}

/* Das Kopfstueck der beiden Einseiter: Maske, Wortmarke, Untertitel.
 *
 * Fuer BEIDE Seiten: sie teilen sich die Huelle des Einstellungsdialogs.
 * Der Untertitel kommt aus `spruch1`/`spruch2` — denselben Schluesseln, die
 * der Startbildschirm benutzt.
 */
/* Die bewegte Systemskizze (seit 3.1.0): zwei Bilder, hell und dunkel, das
 * CSS zeigt das passende. Ein Bild laesst sich nicht anhalten; mit `#still`
 * zeigt die Datei stattdessen das fertige Bild ohne Bewegung. */
function seitenSkizze(st) {
  const huelle = el("figure", "seite-skizze");
  const rollen = el("div", "seite-skizze-bild");
  // Schmal rollt die Skizze seitwaerts, auch mit den Pfeiltasten.
  rollen.tabIndex = 0;
  rollen.setAttribute("role", "group");
  rollen.setAttribute("aria-label", st.skizzeAlt);
  const sprache = Object.keys(I18N).find((k) => k === z.sprache) || "de";
  const bilder = ["hell", "dunkel"].map((art) => {
    const bild = el("img", "bild-" + art);
    bild.alt = st.skizzeAlt;
    bild.addEventListener("error", () => { huelle.hidden = true; });
    rollen.append(bild);
    return [bild, "skizze/" + sprache + "-" + art + ".svg"];
  });
  const knopf = el("button", "tat");
  knopf.type = "button";
  let laeuft = true;
  const zeige = () => {
    for (const [bild, datei] of bilder) bild.src = datei + (laeuft ? "" : "#still");
    knopf.textContent = laeuft ? st.skizzeHalt : st.skizzeLauf;
  };
  knopf.addEventListener("click", () => { laeuft = !laeuft; zeige(); });
  zeige();
  huelle.append(rollen, knopf);
  return huelle;
}

function seitenKopf(st) {
  const kopf = el("div", "seite-kopf");
  const bild = el("img", "maske");
  bild.src = maskeAdresse();
  bild.alt = "";
  const rechts = el("div");
  // Die Wortmarke in drei Stuecken — das CH steht fett, wie ueberall.
  const marke = el("div", "marke");
  marke.append(document.createTextNode("MAS"), el("b", null, "CH"),
               document.createTextNode("ERA"));
  const spruch = el("p", "spruch");
  spruch.append(document.createTextNode(st.spruch1), el("br"),
                document.createTextNode(st.spruch2));
  rechts.append(marke, spruch);
  kopf.append(bild, rechts);
  return kopf;
}

/* Einen Einseiter zeichnen. `welche` ist `hilfe` oder `impressum`.
 *
 * Gebaut mit `createElement` und `textContent`. Der Grundsatz «nie
 * `innerHTML` mit Serverdaten» kennt keine Ausnahme, und eine Ausnahme «das
 * hier ist ja eigener Text» ist der Anfang der naechsten.
 */
function seiteZeigen(welche) {
  const st = t();
  const bloecke = (SEITEN[welche] || {})[z.sprache]
                  || (SEITEN[welche] || {}).de || [];
  $("seite-titel").textContent = st[welche === "hilfe" ? "mHilfe"
                                                      : "mImpressum"];
  const rumpf = $("seite-rumpf");
  rumpf.replaceChildren();
  rumpf.append(seitenKopf(st));

  // Das Inhaltsverzeichnis (seit 3.0.0, Hilfe neu gegliedert): je
  // Ueberschrift ein Knopf, der zu ihr rollt. Knoepfe und keine Anker mit
  // `href="#…"`: ein Anker veraenderte die Adresse des Fensters.
  // Mit Inhaltsverzeichnis (nur die Hilfe) sind die Abschnitte nummeriert
  // und stehen je in einem eigenen `section`.
  const nummeriert = bloecke.some(([a]) => a === "inhalt");
  const ueber = [];
  let ziel = rumpf;
  const nr = (i) => el("span", "seite-nr", String(i).padStart(2, "0"));
  for (const [art, inhalt] of bloecke) {
    if (art === "inhalt") {
      const liste = el("ol", "seite-inhalt");
      bloecke.filter(([a]) => a === "h").forEach(([, titel], i) => {
        const k = el("button", "seite-inhalt-knopf");
        k.type = "button";
        k.append(nr(i + 1), el("span", null, seitenWert(titel)));
        k.addEventListener("click", () => {
          if (ueber[i]) ueber[i].scrollIntoView({ block: "start" });
        });
        const li = el("li");
        li.append(k);
        liste.append(li);
      });
      rumpf.append(liste);
    } else if (art === "h") {
      const h = el("h3", "seite-h");
      if (nummeriert) {
        h.append(nr(ueber.length + 1), el("span", null, seitenWert(inhalt)));
        ziel = el("section", "seite-abschnitt");
        rumpf.append(ziel);
      } else {
        h.textContent = seitenWert(inhalt);
      }
      ueber.push(h);
      ziel.append(h);
    } else if (art === "p") {
      ziel.append(textHinein(el("p", "seite-p"), inhalt));
    } else if (art === "merke") {
      // Der eine Satz, den niemand ueberlesen soll: selbst nachsehen.
      ziel.append(textHinein(el("p", "seite-merke"), inhalt));
    } else if (art === "rot") {
      // Rot heisst hier dasselbe wie ueberall: «geht hinaus». Der Hinweis steht
      // zwischen 03 und 04, weil das der einzige Moment ist, in dem der Anwender
      // das Werkzeug verlaesst — und er ist der einzige rote Absatz der Hilfe.
      // Waere er einer von vielen, sagte die Farbe nichts mehr.
      ziel.append(textHinein(el("p", "seite-rot"), inhalt));
    } else if (art === "ul") {
      const liste = el("ul", "seite-liste");
      for (const zeile of inhalt) {
        liste.append(textHinein(el("li"), zeile));
      }
      ziel.append(liste);
    } else if (art === "tab") {
      const tab = el("div", "seite-tab");
      for (const [links, rechts] of inhalt) {
        const l = el("div", "seite-tab-links");
        // «01 Originaltext»: die Nummer als Marke wie in der Schrittleiste.
        const m = typeof links === "string" && /^(\d\d) (.+)$/.exec(seitenWert(links));
        if (m) l.append(el("span", "seite-schritt", m[1]), el("span", null, m[2]));
        else textHinein(l, links);
        tab.append(l, textHinein(el("div", "seite-tab-rechts"), rechts));
      }
      ziel.append(tab);
    } else if (art === "skizze") {
      ziel.append(seitenSkizze(st));
    } else if (art === "zwei") {
      // Zwei Karten nebeneinander, je mit einem Muster, wie die Stelle in
      // der Datei aussieht: mit Tag im schwarzen Block, oder nur der Block.
      const zwei = el("div", "seite-zwei");
      inhalt.forEach(([titel, text], i) => {
        const karte = el("div", "seite-karte");
        const muster = el("span", "seite-muster", i === 0 ? "[FULLNAME_1]" : "");
        if (i !== 0) muster.classList.add("leer");
        karte.append(el("div", "seite-karte-titel", seitenWert(titel)),
                     muster, textHinein(el("p", "seite-karte-text"), text));
        zwei.append(karte);
      });
      ziel.append(zwei);
    }
  }
  dialogVonOben($("seite"), rumpf);
}

/* Die grosse Ablageflaeche (seit 2.2, Feedback 23.10.2026): die Zeile oben
 * in 01 war zu klein, man musste genau zielen. Sobald eine Datei ueber das
 * Fenster gezogen wird, waechst eine eigene Ebene von der Lage der Zeile
 * auf die ganze Flaeche von der Zeile bis zum unteren Rand des Textfelds.
 *
 * Eine Ebene UEBER der Kachel, kein Umbau: aendert sich das Layout, springt
 * alles darunter. Lage und Groesse kommen gemessen aus dem Skript, die
 * Bewegung aus der `transition` in `maschera.css`.
 */
// Das Netz, wenn weder `drop` noch `dragend` noch das Verlassen des
// Fensters kommt (etwa ein Abbruch mit Escape in manchen Anzeigeschichten).
const ZIEH_NETZ_MS = 2000;

function ablageGrossLage(von, kachel) {
  const r = von.getBoundingClientRect();
  return { top: r.top - kachel.top, left: r.left - kachel.left,
           width: r.width, height: r.height };
}
function ablageGrossSetzen(ebene, l) {
  ebene.style.top = l.top + "px"; ebene.style.left = l.left + "px";
  ebene.style.width = l.width + "px"; ebene.style.height = l.height + "px";
}
/* Die oberste Zeile im Fenster, die nicht unter Kopfzeile oder klebender
 * Schrittleiste liegt. Stand 01
 * halb weggerollt, wuchs die grosse Ablage ueber die Kopfzeile hinaus. */
function ablageOben() {
  let oben = 0;
  for (const id of ["kopfzeile", "schritte"]) {
    const e = $(id);
    if (!e) continue;
    const r = e.getBoundingClientRect();
    if (r.height > 0) oben = Math.max(oben, r.bottom);
  }
  return Math.max(0, oben);
}
function ablageGrossAuf() {
  const ebene = $("ablage-gross");
  if (!ebene.hidden) return;
  clearTimeout(z.ablageGrossUhr);
  const kachel = $("b01").getBoundingClientRect();
  const zeile = $("ablagezeile");
  const rumpf = $("rumpf01");
  const start = ablageGrossLage(zeile, kachel);
  const unten = ablageGrossLage(rumpf, kachel);
  ebene.classList.remove("auf");
  ablageGrossSetzen(ebene, start);
  ebene.hidden = false;
  void ebene.offsetWidth;              // Startlage gilt, bevor sie waechst
  ebene.classList.add("auf");
  // Nie ueber Kopfzeile und Schrittleiste: oben abschneiden, unten bleibt.
  const ende = unten.top + unten.height;
  const top = Math.max(start.top, ablageOben() + 8 - kachel.top);
  ablageGrossSetzen(ebene, { top, left: start.left, width: start.width,
                             height: Math.max(0, ende - top) });
}
// Die ferne Ablage so gross wie die grosse in 01, auch
// wenn 01 gerade nicht im Bild ist: gemessen wird dieselbe Zeile und dasselbe
// Textfeld. Hoechstens so gross, dass sie ganz ins Fenster passt.
function ablageFernMass(fern) {
  const kachel = $("b01").getBoundingClientRect();
  const start = ablageGrossLage($("ablagezeile"), kachel);
  const unten = ablageGrossLage($("rumpf01"), kachel);
  let breite = start.width;
  let hoehe = unten.top + unten.height - start.top;
  // In der KI-Ansicht ist 01 ausgeblendet und misst null. Dann gilt die
  // Breite einer sichtbaren Karte und die Haelfte der Fensterhoehe.
  if (hoehe < 120) {
    const sichtbar = [...document.querySelectorAll("main.raster .bereich")]
      .map((k) => k.getBoundingClientRect().width).filter((b) => b > 0);
    breite = sichtbar.length ? Math.max(...sichtbar) : window.innerWidth * 0.9;
    hoehe = window.innerHeight * 0.5;
  }
  breite = Math.min(breite, window.innerWidth * 0.96);
  hoehe = Math.min(hoehe, window.innerHeight * 0.85);
  fern.style.width = `${Math.round(breite)}px`;
  fern.style.height = `${Math.round(hoehe)}px`;
}
function ablageGrossZu() {
  const ebene = $("ablage-gross");
  if (ebene.hidden) return;
  ebene.classList.remove("auf", "drueber");
  const zeile = $("ablagezeile");
  ablageGrossSetzen(ebene, ablageGrossLage(zeile, $("b01").getBoundingClientRect()));
  clearTimeout(z.ablageGrossUhr);
  z.ablageGrossUhr = setTimeout(() => { ebene.hidden = true; }, 180);
}

function seiteSchliessen() {
  $("seite").hidden = true;
  fokusZurueck($("seite"));
}

/* Ein Klick auf den Hintergrund schliesst einen Dialog, aber nur, wenn der
 * Druck UND das Loslassen dort liegen. Wer in einem
 * Feld Text markiert und die Maus dabei ueber den Rand zieht, loest sonst
 * beim Loslassen einen `click` am gemeinsamen Vorfahren aus, also am
 * Hintergrund, und der Dialog schloss mitten im Markieren.
 */
function hintergrundSchliesst(hg, schliessen) {
  let unten = false;
  hg.addEventListener("pointerdown", (e) => { unten = e.target === hg; });
  hg.addEventListener("click", (e) => {
    const dort = unten && e.target === hg;
    unten = false;
    if (dort) schliessen();
  });
}

/* «Nach Updates suchen»: fragt `POST /api/neueste` und zeigt das Ergebnis in
 * derselben Huelle wie Hilfe und Impressum. Gefragt wird NUR hier, auf Klick.
 * Der Verweis zur Download-Seite steht in jedem Fall da — auch wenn GitHub
 * nicht erreichbar ist, ist der Weg zur neuesten Fassung bekannt.
 */
async function neuesteZeigen(seite) {
  const st = t();
  $("seite-titel").textContent = st.mUpdate;
  const rumpf = $("seite-rumpf");
  rumpf.replaceChildren();
  rumpf.append(seitenKopf(st));
  const zeile = el("p", "seite-p", st.neuesteSucht);
  rumpf.append(zeile);
  const verweis = el("a", "seite-p", st.neuesteSeite);
  verweis.href = seite;
  verweis.target = "_blank";
  verweis.rel = "noopener noreferrer";
  dialogVonOben($("seite"), rumpf);
  try {
    const a = await fetch("/api/neueste", { method: "POST" });
    const d = await a.json().catch(() => ({}));
    if (!a.ok) throw serverFehler(d, a.status);
    const satz = (d.neuer ? st.neuesteNeu : st.neuesteAktuell)
      .replace("{neueste}", String(d.neueste || ""))
      .replace("{aktuell}", String(d.aktuell || ""));
    zeile.textContent = satz;
  } catch (e) {
    zeile.className = "seite-p fehler-text";
    zeile.textContent = fehlerText(e);
  }
  if (seite) rumpf.append(verweis);
}

const RECHNET_GRUND = {
  keine_im_paket: "dieses Paket nutzt keine Grafikkarte",
  abgeschaltet: "die Grafikkarte ist mit MASCHERA_RECHENWERK=cpu abgeschaltet",
  kein_treiber: "keine nutzbare Grafikkarte oder kein passender Treiber gefunden",
  rechnet_anders: "die Grafikkarte rechnete nicht genau gleich",
  nicht_schneller: "die Grafikkarte war nicht deutlich schneller",
  ausgefallen: "die Grafikkarte ist während der Arbeit ausgefallen",
  uebernommen: "gleich genau und schneller",
};

/* Grafikkarte oder Prozessor, und warum (seit 4.0.0, `core/rechenwerk.py`). */
function rechnetText(r) {
  if (!r) return [];
  const wer = r.grafikkarte ? `Grafikkarte (${r.anbieter || "?"})` : "Prozessor";
  const art = r.fehlerart ? `, ${r.fehlerart}` : "";
  const zeilen = [`Rechnet mit: ${wer}: ${RECHNET_GRUND[r.grund] || r.grund || "?"}${art}`];
  const werte = [];
  if (Number.isFinite(r.ms_grafikkarte) && Number.isFinite(r.ms_prozessor)) {
    werte.push(`Grafikkarte ${r.ms_grafikkarte} ms, Prozessor ${r.ms_prozessor} ms`);
  }
  if (Number.isFinite(r.abweichung)) werte.push(`Abweichung ${r.abweichung.toFixed(6)}`);
  if (werte.length) zeilen.push(`  Probe beim Start: ${werte.join(", ")}`);
  return zeilen;
}

/* «Fehler melden»: ein Dialog statt
 * eines Verweises. Er sagt, was in eine Meldung gehoert, warnt vor echten
 * Personendaten und zeigt die Systeminfo (Gesamtanalyse G23), bevor sie
 * kopiert wird. Nur Felder aus `/api/zustand` und die Sprache der
 * Oberflaeche; kein Text, kein Pfad. Der Modellname ist der Ordnername.
 * Die Systeminfo geht NICHT in der Adresse mit: so verlaesst nichts den
 * Rechner, bevor die Meldung auf GitHub abgeschickt wird. Die Adressen
 * stehen in `adressen.json`. */
function systeminfoText(d) {
  const modell = d.modell ? String(d.modell).split(/[\\/]/).pop() : "ohne Modell";
  return [
    `MASCHERA ${d.version || "?"}`,
    `Paket: ${d.paket || "?"}`,
    `System: ${d.system || "?"}, Python ${d.python || "?"}`,
    `Modell: ${modell}, Labelvertrag ${String(d.label_hash || "?").slice(0, 8)}, ${d.tags || "?"} Tags`,
    ...rechnetText(d.rechnet),
    `Oberfläche: ${z.sprache}`,
    // Die letzten technischen Fehler (seit 2.8.0, Ge24): Zeit, Schluessel,
    // Art. Der Server schickt nie den Text einer Ausnahme mit.
    ...(Array.isArray(d.ereignisse) && d.ereignisse.length
      ? ["Letzte Fehler:", ...d.ereignisse.map(e =>
          `  ${e.zeit || "?"} ${e.schluessel || "?"} (${e.art || "?"})`)]
      : []),
  ].join("\n");
}

async function fehlerMeldenZeigen(eintrag) {
  // Auf der Teststufe mit Meldefach das eigene Formular.
  if (meldungMoeglich()) { testMeldungZeigen(); return; }
  const st = t();
  $("seite-titel").textContent = st.mFehler;
  const rumpf = $("seite-rumpf");
  rumpf.replaceChildren();
  rumpf.append(seitenKopf(st));
  rumpf.append(el("p", "seite-p", st.fehlerSchritte));
  rumpf.append(el("p", "seite-p fehler-warnung", st.fehlerWarnung));
  const kasten = el("pre", "systeminfo", "…");
  rumpf.append(kasten);
  const bescheid = el("p", "seite-p", "");
  const kopiere = async () => {
    try { await navigator.clipboard.writeText(kasten.textContent); }
    catch (e) { return; }
    bescheid.textContent = st.systeminfoKopiert;
  };
  const zeile = el("div", "fehler-knoepfe");
  // Ein echter Verweis wie die anderen Menueeintraege: so oeffnet ihn auch das
  // eigene Fenster im Browser. Kopiert wird beim Klick, davor.
  const oeffnen = el("a", "tat haupt", st.fehlerKopierenOeffnen);
  oeffnen.href = eintrag.url || "";
  oeffnen.target = "_blank";
  oeffnen.rel = "noopener noreferrer";
  oeffnen.addEventListener("click", () => { kopiere(); });
  const nur = el("button", "tat", st.fehlerNurKopieren);
  nur.type = "button";
  nur.addEventListener("click", kopiere);
  zeile.append(oeffnen, nur);
  rumpf.append(zeile, bescheid);
  if (eintrag.sicherheit) {
    const s = el("p", "seite-p", st.fehlerSicherheit + " ");
    const a = el("a", null, st.fehlerSicherheitLink);
    a.href = eintrag.sicherheit;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    s.append(a);
    rumpf.append(s);
  }
  rumpf.append(el("p", "seite-p", st.fehlerOhneKonto));
  dialogVonOben($("seite"), rumpf);
  try {
    const a = await fetch("/api/zustand");
    const d = await a.json().catch(() => ({}));
    if (!a.ok) throw serverFehler(d, a.status);
    kasten.textContent = systeminfoText(d);
  } catch (e) {
    kasten.textContent = fehlerText(e);
  }
}

/* «Versionshinweise» (seit 2.5): derselbe Text wie die Releases auf
 * GitHub, in vier Sprachen. Er reist in `versionshinweise.json` mit dem Paket
 * und kommt vom EIGENEN Server, wie `adressen.json`; nach draussen geht
 * nichts. Gefuehrt wird die Datei von `tools/versionshinweise.py`.
 *
 * Der Text ist Markdown in einer kleinen Teilmenge. Gebaut wird er mit
 * `createElement` und `textContent`, nie mit `innerHTML`, auch wenn er aus
 * dem eigenen Paket kommt (siehe `seiteZeigen`).
 */
function mdZeile(knoten, text) {
  // **fett**, *schraeg*, `code`. Was nicht passt, bleibt Text.
  const teile = String(text).split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*)/);
  for (const t of teile) {
    if (!t) continue;
    if (t.startsWith("**") && t.endsWith("**") && t.length > 4) {
      knoten.append(el("b", null, t.slice(2, -2)));
    } else if (t.startsWith("`") && t.endsWith("`") && t.length > 2) {
      knoten.append(el("code", null, t.slice(1, -1)));
    } else if (t.startsWith("*") && t.endsWith("*") && t.length > 2) {
      knoten.append(el("em", null, t.slice(1, -1)));
    } else {
      knoten.append(document.createTextNode(t));
    }
  }
  return knoten;
}

function mdBloecke(ziel, text) {
  for (const absatz of String(text || "").split(/\n\s*\n/)) {
    const zeilen = absatz.split("\n");
    if (!absatz.trim()) continue;
    if (zeilen[0].startsWith("## ")) {
      ziel.append(mdZeile(el("h4", "versionen-h"), zeilen[0].slice(3)));
      zeilen.shift();
      if (!zeilen.length) continue;
    }
    if (/^- /.test(zeilen[0])) {
      // Eine Aufzaehlung; eingerueckte Folgezeilen gehoeren zum Punkt davor.
      const liste = el("ul", "seite-liste");
      let punkt = null;
      for (const z0 of zeilen) {
        if (/^- /.test(z0)) {
          punkt = z0.slice(2);
          liste.append(el("li"));
        } else {
          punkt += " " + z0.trim();
        }
        liste.lastChild.replaceChildren();
        mdZeile(liste.lastChild, punkt);
      }
      ziel.append(liste);
    } else {
      ziel.append(mdZeile(el("p", "seite-p"),
                          zeilen.map((x) => x.trim()).join(" ")));
    }
  }
}

async function versionenZeigen() {
  const st = t();
  $("seite-titel").textContent = st.mVersionen;
  const rumpf = $("seite-rumpf");
  rumpf.replaceChildren();
  rumpf.append(seitenKopf(st));
  dialogVonOben($("seite"), rumpf);
  let liste = [];
  try {
    const a = await fetch("versionshinweise.json");
    if (!a.ok) throw serverFehler({}, a.status);
    const d = await a.json();
    liste = Array.isArray(d.fassungen) ? d.fassungen : [];
  } catch (e) {
    liste = [];
  }
  if (!liste.length) {
    rumpf.append(el("p", "seite-p fehler-text", st.versionenLeer));
    return;
  }
  for (const f of liste) {
    const block = el("section", "versionen-fassung");
    const kopf = el("h3", "seite-h versionen-titel", "MASCHERA " + f.fassung);
    // Auf einer Teststufe steht oben der Entwurf fuer das kommende Release
    // (seit 2.10.0): lesen und korrigieren, bevor er auf GitHub geht.
    if (f.entwurf) {
      kopf.append(el("span", "versionen-datum versionen-entwurf", st.versionenEntwurf));
    } else if (f.datum) {
      const [j, m, tg] = String(f.datum).split("-");
      kopf.append(el("span", "versionen-datum",
                     `${Number(tg)}.${Number(m)}.${j}`));
    }
    block.append(kopf);
    mdBloecke(block, f[z.sprache] || f.en || f.de);
    rumpf.append(block);
  }
}

function zeichneBurger() {
  const knopf = $("knopf-burger");
  const menu = $("burgermenu");
  const st = t();
  knopf.title = st.menu;
  menu.replaceChildren();

  // «Nach Updates suchen» faellt weg, wenn die IT es abgeschaltet hat
  // (seit 2.9.0): der Server antwortete ohnehin mit 403, und ein Eintrag,
  // der nur eine Absage bringt, liest sich als Fehler.
  const sichtbar = z.adressen.filter(
    (e) => e && e.schluessel
           && !(e.aktion === "neueste" && vorgaben().update_suche === false)
           && (e.dialog ? true
                        : e.selbst ? imEigenenFenster()
                                   : e.url !== undefined));
  // Ohne Eintraege kein Knopf — ein Menue, das leer aufgeht, ist ein Fehler.
  knopf.hidden = !sichtbar.length;
  if (!sichtbar.length) { menu.hidden = true; return; }

  for (const e of sichtbar) {
    const wort = st[e.schluessel] || e.schluessel;
    // Ein Eintrag mit `dialog` fuehrt NICHT hinaus, sondern oeffnet eine Seite
    // im Fenster. Hilfe und Impressum liegen im Paket: ein Werkzeug, das damit
    // wirbt, dass nichts hinausgeht, darf seine eigene Hilfe nicht von einem
    // fremden Server holen.
    if (e.dialog) {
      const b = el("button", null);
      b.type = "button";
      b.append(zeichenSinnbild(e.bild, MENUEBILDER),
               document.createTextNode(wort));
      b.addEventListener("click", () => {
        burgerAuf(false);
        if (e.dialog === "willkommen") willkommenZeigen(0);
        else if (e.dialog === "anleitung") anleitungZeigen(0);
        else if (e.dialog === "versionen") versionenZeigen();
        else if (e.dialog === "fehler") fehlerMeldenZeigen(e);
        else seiteZeigen(e.dialog);
      });
      menu.append(b);
      continue;
    }
    // «Nach Updates suchen» fuehrt nicht hinaus, sondern fragt ueber den
    // eigenen Server nach und zeigt das Ergebnis im Fenster.
    if (e.aktion === "neueste") {
      const b = el("button", null);
      b.type = "button";
      b.append(zeichenSinnbild(e.bild, MENUEBILDER),
               document.createTextNode(wort));
      b.addEventListener("click", () => {
        burgerAuf(false);
        neuesteZeigen(e.url || "");
      });
      menu.append(b);
      continue;
    }
    // «Im Browser oeffnen» im Fenster: ueber die Bruecke (seit 2.8.0). Die
    // Schnittstelle des Fensters braucht seinen Sitzungsschluessel; den kennt
    // nur Python, und ein blosser Verweis oeffnete eine Seite, die nichts
    // kann. Das Skript bekommt den Schluessel nie zu sehen.
    if (e.selbst && imEigenenFenster() && window.pywebview.api
        && typeof window.pywebview.api.im_browser === "function") {
      const b = el("button", null);
      b.type = "button";
      b.append(zeichenSinnbild(e.bild, MENUEBILDER),
               document.createTextNode(wort));
      b.addEventListener("click", () => {
        burgerAuf(false);
        Promise.resolve(window.pywebview.api.im_browser()).catch(() => {});
      });
      menu.append(b);
      continue;
    }
    const ziel = e.selbst ? window.location.href : (e.url || "");
    if (!ziel) {
      // Ein Eintrag OHNE Adresse steht grau da und sagt, warum — ein Knopf,
      // der beim Klick nichts tut, liest sich als Fehler.
      const b = el("button", "tot");
      b.type = "button";
      b.disabled = true;
      b.append(zeichenSinnbild(e.bild, MENUEBILDER),
               document.createTextNode(wort),
               el("span", "spaeter", st.mHilfeBald));
      menu.append(b);
      continue;
    }
    // Ein echter Verweis und kein Knopf mit `location`: so laesst er sich mit
    // der mittleren Maustaste oder dem eigenen Rechtsklickmenue behandeln, wie
    // auf jeder Seite.
    const a = el("a", null);
    a.append(zeichenSinnbild(e.bild, MENUEBILDER),
             document.createTextNode(wort));
    a.href = ziel;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.addEventListener("click", () => burgerAuf(false));
    menu.append(a);
  }
  menu.hidden = !z.burgerOffen;
  knopf.setAttribute("aria-expanded", String(z.burgerOffen));
}

function burgerAuf(offen) {
  // Der Punkt unter dem Fokus verschwindet mit dem Menue: der Knopf nimmt ihn.
  if (!offen && $("burgermenu").contains(document.activeElement)) $("knopf-burger").focus();
  z.burgerOffen = offen;
  zeichneBurger();
}

/* Das Menue am Splitknopf fuer das maskierte Dokument:
 * zwei Wege, je mit dem Zeichen zum Herunterladen. Der gewaehlte wird
 * gemerkt und steht danach links im Knopf (wie das Haekchen davor,
 * Entscheid 12.12.2026), und die Datei kommt sofort.
 */
const DOK_RUNTER = ["M12 3v13", "m7 11 5 5 5-5", "M4 21h16"];
function zeichneDokumentmenu(format) {
  const menu = $("dokumentmenu");
  menu.replaceChildren();
  for (const mitTags of [true, false]) {
    const satz = (mitTags ? t().dokMitTags : t().dokGeschwaerzt).replace("{}", format);
    const b = el("button");
    b.classList.toggle("aktiv", mitTags === z.dokumentTags);
    b.type = "button";
    b.setAttribute("role", "menuitem");
    b.append(zeichenSinnbild("runter", { runter: DOK_RUNTER }), el("span", null, satz));
    b.addEventListener("click", (e) => {
      e.stopPropagation();
      menu.hidden = true;
      tagsMerken(mitTags);
      zeichne();
      dokumentHerunter();
    });
    menu.append(b);
  }
}

function zeichneDienstmenu() {
  const menu = $("dienstmenu");
  menu.replaceChildren();
  for (const d of dienstAlphabetisch(z.dienste)) {
    const b = el("button", d.id === z.dienst ? "aktiv" : null, d.name);
    b.type = "button";
    b.addEventListener("click", () => {
      z.dienst = d.id;
      menu.hidden = true;
      $("knopf-dienstmenu").setAttribute("aria-expanded", "false");
      zeichne();
      // Sofort merken, nicht erst beim naechsten Schliessen der Einstellungen:
      // sonst stuende nach dem Neuladen wieder der alte Dienst da.
      sichereEinstellungen().catch(() => {});
    });
    menu.append(b);
  }
}

export { ablagefachMoeglich, ablageFernMass, ablageGrossAuf, ablageGrossZu, ablageOben, auchLokal,
  burgerAuf, dienstOeffnenAlsVerweis, dienstUeberVerweis, hintergrundSchliesst, imEigenenFenster,
  ladeAdressen, SEITEN, seitenKopf, seiteSchliessen, zeichneBurger, zeichneDienstmenu,
  zeichneDokumentmenu, ZIEH_NETZ_MS };
