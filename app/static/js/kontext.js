/* MASCHERA, Oberflaeche: Spalte 2: der maskierte Text, Tooltips und das Kontextmenue als Korrekturweg, Vokabular, Hinweise, Beschriftung, 05.
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`.
 */

"use strict";

import { $, el, farbe, frage, FREQUENT, PH_RE, t, TAG_GRUPPEN, typOf, vorgaben,
        z } from "./grund.js";
import { KNOPFBILDER, zeichenSinnbild } from "./sinnbilder.js";
import { tippWeg } from "./maskentext.js";
import { zeichne } from "./ansicht.js";
import { tagmenuWischAn } from "./verbinde.js";
import { meldeVok } from "./vokabular.js";
import { suchfeldMitKreuz } from "./start.js";

/* ========================================================================
 * Kontextmenue — der Korrekturweg
 *
 * **Ohne ihn muss der Anwender jedes Leck und jede Uebermaskierung
 * hinnehmen.** Die Oberflaeche zeigt, was die Kette gefunden hat, und
 * laesst sich hier widersprechen.
 *
 * **Korrekturen leben NUR im Browser.** Sie aendern `z.antwort` und das
 * Woerterbuch, gehen aber nie an den Server zurueck — es gibt keinen
 * Endpunkt dafuer, und es soll keinen geben. Ein neuer Maskierlauf
 * verwirft sie. Das ist der Preis dafuer, dass der Server zustandslos
 * bleibt und ein Dokument zur Zeit verarbeitet.
 * ====================================================================
 */

/* Was der Rechtsklick meint: eine Auswahl, sonst das Wort darunter.
 *
 * **Knoten und Versatz muessen aus DERSELBEN Quelle stammen.** Wer den
 * Versatz von `caretPositionFromPoint` nimmt und den Knoten selbst raet,
 * bekommt einen Versatz in einen anderen Text — das Menue nennt dann ein
 * Wort, auf das der Zeiger nie stand, und die Maske landet falsch.
 *
 * Eine Auswahl schlaegt alles, und das loest mehrteilige Namen mit:
 * «Maschera Immobilien AG» ist ein ORG und drei Woerter — markieren,
 * rechtsklicken, Tag waehlen. Ohne Auswahl bekaeme man nur «Immobilien».
 */
/* `x`/`y` sind der KLICKPUNKT und optional.
 *
 * Das Wort aus `window.getSelection` zu lesen setzt voraus, dass ein
 * Rechtsklick die Einfuegemarke bewegt — das ist Browserverhalten und keine
 * Zusage der Norm. Der Klickpunkt ist die verlaesslichere Quelle; die Marke
 * bleibt Rueckfall.
 *
 * `caretRangeFromPoint` ist Chromium, `caretPositionFromPoint` die Norm
 * und Firefox. Beide sind da, wo sie gebraucht werden.
 */
/* Was ein Wort begrenzt. EINE Quelle — der maskierte Text und die Felder
 * teilen sie sich, sonst zerfaellt «dasselbe Wort» in zwei Auslegungen. */
const WORTGRENZE = /[\s.,;:!?()\[\]{}"'«»<>\/\\]/;

/* Die Wortgrenzen um eine Stelle in einer Zeichenkette. */
function wortgrenzen(text, pos) {
  let a = Math.max(0, Math.min(pos, text.length)), b = a;
  while (a > 0 && !WORTGRENZE.test(text[a - 1])) a--;
  while (b < text.length && !WORTGRENZE.test(text[b])) b++;
  return [a, b];
}

function auswahlOderWort(x, y) {
  const sel = window.getSelection && window.getSelection();
  if (!sel) return null;

  // Eine echte Auswahl schlaegt alles — der Anwender hat gesagt, was er
  // meint.
  if (!sel.isCollapsed) {
    const gewaehlt = String(sel).trim();
    if (gewaehlt) return gewaehlt;
  }

  // Sonst das Wort unter dem Zeiger, an Wortgrenzen. Der Klickpunkt zuerst,
  // die Einfuegemarke als Rueckfall.
  let knoten = null, versatz = 0;
  if (typeof x === "number" && typeof y === "number") {
    if (document.caretRangeFromPoint) {
      const r = document.caretRangeFromPoint(x, y);
      if (r) { knoten = r.startContainer; versatz = r.startOffset; }
    } else if (document.caretPositionFromPoint) {
      const pos = document.caretPositionFromPoint(x, y);
      if (pos) { knoten = pos.offsetNode; versatz = pos.offset; }
    }
  }
  if (!knoten || knoten.nodeType !== 3) {
    knoten = sel.anchorNode;
    versatz = sel.anchorOffset;
  }
  if (!knoten || knoten.nodeType !== 3) return null;
  const text = knoten.nodeValue || "";
  const [a, b] = wortgrenzen(text, versatz);
  const wort = text.slice(a, b).trim();
  return wort || null;
}

/* Das Rechtsklickmenue in den Textfeldern.
 *
 * Es gibt es, weil pywebview `NoContextMenu` setzt: im eigenen Fenster kaeme
 * sonst gar keines, und Ctrl+V allein hilft nur, wer die Tastatur nimmt.
 *
 * Warum HIER gebaut und nicht in Qt: das volle Qt-Menue traegt «Zurueck»,
 * «Neu laden» und «Seitenquelltext» — genau danach soll dieses Fenster nicht
 * aussehen. Und ein eigenes Menue wirkt im Browser genauso, ohne zweiten
 * Weg fuer dieselbe Sache.
 */
function zeichneFeldKontext(x, y, feld) {
  const menu = $("kontext");
  const st = t();
  menu.replaceChildren();
  // Drei feste Eintraege — hier rollt nie etwas, also auch kein Streifen.
  menu.classList.remove("tagmenu");
  z.kontext = null;

  // Ohne Auswahl das Wort unter der Einfuegemarke NEHMEN UND MARKIEREN.
  // Im eigenen Fenster laesst sich mit der Maus nicht immer markieren; dann
  // bestimmt der Klick das Wort, und die gesetzte Markierung SAGT, welches es
  // ist.
  let a = feld.selectionStart || 0;
  let b = feld.selectionEnd || 0;
  if (b <= a) {
    const [wa, wb] = wortgrenzen(feld.value, a);
    if (wb > wa) {
      a = wa; b = wb;
      feld.setSelectionRange(a, b);
    }
  }
  const markiert = b > a;

  const eintrag = (text, aktiv, tu, sinnbild) => {
    const k = el("button");
    k.type = "button";
    k.disabled = !aktiv;
    const marke = el("span", "marke");
    if (sinnbild) marke.append(zeichenSinnbild(sinnbild));
    k.append(marke, document.createTextNode(text));
    if (aktiv) k.addEventListener("click", async () => {
      kontextSchliessen();
      await tu();
    });
    menu.append(k);
  };

  eintrag(st.kAusschneiden, markiert, async () => {
    const w = feld.value.slice(a, b);
    try { await navigator.clipboard.writeText(w); } catch (e) { return; }
    feldSetzen(feld, feld.value.slice(0, a) + feld.value.slice(b), a);
  }, "ausschneiden");
  eintrag(st.kKopieren, markiert, async () => {
    try { await navigator.clipboard.writeText(feld.value.slice(a, b)); }
    catch (e) { /* verweigert — nichts vortaeuschen */ }
  }, "kopieren");
  eintrag(st.kEinfuegen, true, async () => {
    let w = "";
    try { w = await navigator.clipboard.readText(); }
    catch (e) {
      // ⚠️ Kein stilles Nichts. Firefox gibt die Zwischenablage nicht
      // heraus, und dann ist Ctrl+V der Weg — das gehoert gesagt.
      meldeVok(st.einfuegenHinweis);
      return;
    }
    feldSetzen(feld, feld.value.slice(0, a) + w + feld.value.slice(b),
               a + w.length);
  }, "einfuegen");

  menu.hidden = false;
  menu.style.left = "0px";
  menu.style.top = "0px";
  // ⚠️ Die Breite zuruecksetzen. Beide Menues teilen sich DASSELBE Element;
  // das Tagmenue nagelt sie fest, und ohne diese Zeile erbte das Feldmenue
  // die Breite des zuletzt geoeffneten Tagmenues.
  menu.style.width = "";
  const r = menu.getBoundingClientRect();
  menu.style.left = Math.max(8, Math.min(x, window.innerWidth - r.width - 8))
    + "px";
  menu.style.top = Math.max(8, Math.min(y, window.innerHeight - r.height - 8))
    + "px";
}

/* Ist hier ein Schreibfeld — und welches?
 *
 * `closest()` waere kuerzer, aber die Pruefung fuehrt eine strenge
 * Attrappe, in der nicht jedes Element es kennt. Selbst hochlaufen traegt
 * ueberall.
 *
 * `password` ist ausdruecklich NICHT dabei: das Menue kann kopieren, und
 * ein Kennwort gehoert nicht in die Zwischenablage. `checkbox`, `radio`
 * und `file` haben nichts zu markieren.
 */
const SCHREIBARTEN = ["text", "search", "url", "email", "tel", "number"];

function schreibfeld(ziel) {
  let k = ziel;
  for (let tiefe = 0; k && tiefe < 8; tiefe++) {
    const tag = String(k.tagName || "").toUpperCase();
    if (tag === "TEXTAREA") return (k.disabled || k.readOnly) ? null : k;
    if (tag === "INPUT") {
      const art = String(k.type || "text").toLowerCase();
      if (!SCHREIBARTEN.includes(art)) return null;
      return (k.disabled || k.readOnly) ? null : k;
    }
    k = k.parentNode || null;
  }
  return null;
}

/* Ein Feld aendern und dabei melden, dass es sich geaendert hat. Ohne das
 * `input`-Ereignis merkt die Oberflaeche nichts — der Knopf «Maskieren»
 * bliebe grau, obwohl Text dasteht. */
function feldSetzen(feld, wert, marke) {
  feld.value = wert;
  // ⚠️ Den Fokus ZURUECKGEBEN. Der Klick auf den Menueeintrag hat ihn
  // mitgenommen, und `kontextSchliessen()` versteckt danach das Element, in
  // dem er sitzt — die Einfuegemarke landet auf `<body>`. Wer im Feld
  // weiterschreiben will, muss erst wieder hineinklicken. `focus()` VOR dem
  // Setzen der Marke: ein Feld, das den Fokus bekommt, richtet sie sonst
  // selbst neu aus.
  feld.focus();
  feld.selectionStart = feld.selectionEnd = marke;
  feld.dispatchEvent(new Event("input", { bubbles: true }));
}

/* Hat das Bearbeiten einen Platzhalter zerschlagen?
 *
 * ⚠️ NUR UNBEKANNTE werden gemeldet, nicht fehlende. Einen Platzhalter zu
 * LOESCHEN ist erlaubt — genau dafuer ist das Bearbeiten da, wenn etwas
 * faelschlich maskiert wurde. Aber ein `[FULLNAM_1]` mit Tippfehler ist
 * kein Platzhalter mehr: er bleibt am Ende stehen, im fertigen Text, und
 * sieht dort aus wie eine Maskierung, die gewirkt hat.
 *
 * `POST /api/zurueckwandeln` meldet denselben Fall am Ende noch einmal.
 * Hier ist er billiger zu beheben — der Anwender steht noch im Text.
 */
function pruefePlatzhalter() {
  if (!z.antwort) return;
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  if (!Object.keys(wb).length) return;
  const text = z.antwort.maskiert || "";
  const unbekannt = [];
  PH_RE.lastIndex = 0;
  let m;
  while ((m = PH_RE.exec(text)) !== null) {
    if (!(m[0] in wb) && !unbekannt.includes(m[0])) unbekannt.push(m[0]);
  }
  if (unbekannt.length) {
    meldeVok(t().phUnbekannt.replace("{liste}", unbekannt.join(", ")));
  }
}

function kontextSchliessen() {
  z.kontext = null;
  z.kontextSuche = "";
  $("kontext").hidden = true;
}

/* Eine neue Nummer fuer ein Tag — die naechste freie ueber das ganze
 * Dokument. Derselbe Wert traegt denselben Platzhalter; eine Nummer zweimal
 * zu vergeben hiesse, zwei verschiedene Werte beim Zurueckwandeln zu
 * verwechseln.
 */
function naechsterPlatzhalter(tag) {
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  const benutzt = new Set(Object.keys(wb));
  for (const sp of ((z.antwort && z.antwort.spans) || [])) {
    if (sp.platzhalter) benutzt.add(sp.platzhalter);
  }
  let n = 1;
  while (benutzt.has(`[${tag}_${n}]`)) n++;
  return `[${tag}_${n}]`;
}

/* Maske entfernen: Platzhalter im Text durch den Originalwert ersetzen. */
function maskeEntfernen(ph) {
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  const wert = wb[ph];
  if (wert === undefined) return false;
  z.antwort.maskiert = z.antwort.maskiert.split(ph).join(wert);
  delete z.antwort.woerterbuch[ph];
  z.antwort.spans = (z.antwort.spans || [])
    .filter((sp) => sp.platzhalter !== ph);
  return true;
}

/* Einen Wert maskieren, der bisher im Klartext stand. */
function wertMaskieren(wert, tag) {
  if (!z.antwort || !wert) return false;
  const ph = naechsterPlatzhalter(tag);
  if (!z.antwort.maskiert.includes(wert)) return false;

  // Nur an WORTGRENZEN ersetzen. Jedes Vorkommen der Zeichenkette zu
  // ersetzen traefe «Damen» auch in «Sehr geehrte Damen», und ein kurzer Wert
  // wie «AG» oder «Bern» schluege mitten in anderen Woertern zu.
  //
  // ALLE passenden Vorkommen bleiben richtig: derselbe Wert an anderer Stelle
  // im Klartext waere ein Leck, und genau dafuer gibt es `propagation` in der
  // Kette. Von Hand darf es nicht schlechter sein.
  const eck = wert.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const muster = new RegExp("(?<![\\p{L}\\p{N}])" + eck
                            + "(?![\\p{L}\\p{N}])", "gu");
  // NUR im Klartext zwischen den Platzhaltern. `[`, `_` und `]` sind keine
  // Buchstaben: eine Hausnummer «1» traf sonst die Nummer in [FULLNAME_1],
  // und «ORG» den Namen in [ORG_1] (Gegenpruefung 28.11.2026).
  const teile = z.antwort.maskiert.split(/(\[[A-Za-z][A-Za-z0-9_]*_\d+[a-z]*\])/);
  let getroffen = false;
  for (let i = 0; i < teile.length; i += 2) {
    muster.lastIndex = 0;
    if (muster.test(teile[i])) {
      getroffen = true;
      muster.lastIndex = 0;
      teile[i] = teile[i].replace(muster, ph);
    }
  }
  if (!getroffen) return false;
  z.antwort.maskiert = teile.join("");
  z.antwort.woerterbuch = z.antwort.woerterbuch || {};
  z.antwort.woerterbuch[ph] = wert;
  z.antwort.spans = z.antwort.spans || [];
  z.antwort.spans.push({
    tag: tag, platzhalter: ph, quelle: "manuell", vertrauen: null,
    bspd: !!(z.tags[tag] || {}).bspd, start: null, end: null,
  });
  return true;
}

/* Das Tag einer bestehenden Maske wechseln. */
function tagWechseln(ph, neuTag) {
  // Pflicht-Tag der IT nur in einen anderen Pflicht-Tag (D3).
  if (istPflicht(ph) && !istPflicht(`[${neuTag}_1]`)) return false;
  const wb = (z.antwort && z.antwort.woerterbuch) || {};
  const wert = wb[ph];
  if (wert === undefined) return false;
  const neuPh = naechsterPlatzhalter(neuTag);
  z.antwort.maskiert = z.antwort.maskiert.split(ph).join(neuPh);
  delete z.antwort.woerterbuch[ph];
  z.antwort.woerterbuch[neuPh] = wert;
  z.antwort.spans = (z.antwort.spans || []).map((sp) =>
    sp.platzhalter === ph
      ? { ...sp, tag: neuTag, platzhalter: neuPh, quelle: "manuell",
          vertrauen: null, bspd: !!(z.tags[neuTag] || {}).bspd }
      : sp);
  return true;
}

/* Das Menue zeichnen. */
function zeichneKontext(x, y, lage, lageBehalten) {
  tippWeg();
  const menu = $("kontext");
  const st = t();
  menu.replaceChildren();
  // Nur DIESES Menue bekommt den Rollbalkenstreifen und den Wisch-Horcher
  // (`verbinde.js`); das Feldmenue nimmt die Klasse gleich wieder weg.
  menu.classList.add("tagmenu");
  tagmenuWischAn();
  z.kontext = lage;

  const kopf = el("div", "kopf");
  kopf.append(el("div", "wert", lage.ph
    ? (z.antwort.woerterbuch[lage.ph] || lage.ph) : lage.wort));
  kopf.append(el("div", "unter", lage.ph
    ? lage.ph + " · " + ((st.maskiertDurch || {})[lage.quelle] || st.maskiertSonst)
    : st.nichtMaskiert));
  // Dass ein anderes Tag den Typ aendert, sah niemand.
  if (lage.ph) kopf.append(el("div", "unter typhinweis", st.typHinweis));
  menu.append(kopf);

  let weg = null;
  if (lage.ph) {
    weg = el("button", "entfernen");
    weg.type = "button";
    // Dasselbe Kreuz wie im Vokabular (seit 2.1), kein Schriftzeichen.
    const kreuz = el("span", "marke kreuz");
    kreuz.append(zeichenSinnbild("schliessen", KNOPFBILDER));
    weg.classList.add("mit-kreuz");
    weg.append(kreuz, document.createTextNode(st.maskeWeg));
    if (istPflicht(lage.ph)) {
      weg.disabled = true;
      weg.title = t().pflichtHinweis;
    }
    weg.addEventListener("click", () => handlungEntfernen(lage));
  }

  const eintrag = (tag) => {
    const meta = z.tags[tag] || {};
    const b = el("button", "tagwahl");
    b.type = "button";
    b.dataset.tag = tag;
    // Drei Zeichen, drei Aussagen — nie zwei gleichzeitig, sonst wird die
    // Spalte unlesbar. Reihenfolge: gesetzt schlaegt bsPD schlaegt Pruefsumme.
    let marke = " ", klasse = "marke";
    if (lage.ph && typOf(lage.ph) === tag) { marke = "•"; klasse += " jetzt"; }
    else if (meta.bspd) { marke = "⚠"; klasse += " bspd"; }
    else if (meta.pruefsumme) { marke = "✓"; klasse += " pruef"; }
    b.append(el("span", klasse, marke));
    // Dieselben Farben wie die Plaketten im maskierten Text: wer `[ORG_1]`
    // sucht, sucht nach der Farbe, die er im Text gesehen hat.
    const c = farbe(tag);
    const punkt = el("i", "punkt");
    punkt.style.background = c[1];
    b.append(punkt);
    const name = el("span", "tagname", tag);
    name.style.color = c[2];
    b.append(name);
    if (meta.bezeichnung) b.append(el("span", "bez", meta.bezeichnung));
    // `CANTON` und alles andere `tag_only` bleibt ohnehin im Klartext. Ein
    // Eintrag, der sich anklicken laesst und nichts tut, ist schlechter als
    // einer, der sichtbar gesperrt ist. Das Feld heisst `aktion` (deutsch, wie
    // der Server es liefert).
    if (meta.aktion && meta.aktion !== "mask") {
      b.disabled = true;
      b.title = st.starrHinweis;
    } else if (lage.ph && istPflicht(lage.ph) && !istPflicht(`[${tag}_1]`)) {
      // Ein Pflicht-Platzhalter wird kein freier Tag: danach waere
      // «Entfernen» offen (Durchsicht 8.12.2026, D3).
      b.disabled = true;
      b.title = st.pflichtHinweis;
    } else {
      b.addEventListener("click", () => handlungTag(lage, tag, meta));
    }
    return b;
  };

  /* Suche: filtert nach Tag und Bezeichnung. Treffer
   * bleiben in ihren Gruppen, und jede Gruppe mit Treffern steht offen — wer
   * «adr» tippt, sieht die Anschrift und nicht eine neue, flache Liste.
   *
   * Das Menue zeichnet sich bei jedem Zeichen neu; das Feld bekommt danach
   * Fokus und Einfuegemarke zurueck.
   */
  const suche = (z.kontextSuche || "").trim().toLowerCase();
  const passt = (tag) => !suche || tag.toLowerCase().includes(suche)
    || ((z.tags[tag] || {}).bezeichnung || "").toLowerCase().includes(suche);
  const feld = document.createElement("input");
  feld.type = "search";
  feld.className = "tagsuche suchfeld";
  feld.id = "kontext-suche";
  feld.placeholder = st.suchen;
  feld.setAttribute("aria-label", st.suchen);
  feld.autocomplete = "off";
  feld.spellcheck = false;
  feld.value = z.kontextSuche || "";
  feld.addEventListener("input", () => {
    z.kontextSuche = feld.value;
    const pos = feld.selectionStart;
    zeichneKontext(x, y, lage, true);
    const neu = $("kontext-suche");
    if (neu) { neu.focus(); neu.setSelectionRange(pos, pos); }
  });
  // Enter nimmt den einzigen Treffer — sonst nichts.
  feld.addEventListener("keydown", (e) => {
    if (e.key !== "Enter") return;
    const k = [...menu.querySelectorAll("button.tagwahl:not(:disabled)")];
    // Ein haeufiges Tag steht zweimal da, unter «Häufig» und in seiner Rubrik.
    if (new Set(k.map((b) => b.dataset.tag)).size === 1) { e.preventDefault(); k[0].click(); }
  });
  // «Maske entfernen» und die Suche auf EINER Zeile.
  // Ohne Platzhalter gibt es nichts zu entfernen; dann hat die Suche die
  // Zeile fuer sich.
  const werkzeile = el("div", "werkzeile");
  if (weg) werkzeile.append(weg);
  werkzeile.append(feld);
  menu.append(werkzeile);
  suchfeldMitKreuz(feld);
  // Nur die Gruppen rollen (seit 2.1): Kopf und Suche stehen fest, und der
  // Rollbalken laeuft nicht mehr ueber alles.
  const rollen = el("div", "tagrollen");
  menu.append(rollen);

  /* Gruppen, jede aufklappbar — auch «Häufig».
   *
   * Die Reihenfolge ist die von `TAG_GRUPPEN`, nicht alphabetisch. Sie folgt
   * dem Dokument: Person, Herkunft, Anschrift, Erreichbarkeit — so sucht
   * jemand, der einen Brief vor sich hat.
   *
   * Jede Rubrik wird von Hand auf- und zugeklappt, und offene bleiben offen
   * (seit 2.1, Feedback 21.10.2026: wer eine zweite oeffnet und die erste
   * dabei verliert, kommt nicht mehr mit). Bis 2.0 war nur EINE offen.
   */
  const uebrig = new Set(Object.keys(z.tags));
  for (const g of Object.keys(TAG_GRUPPEN)) {
    for (const tag of TAG_GRUPPEN[g]) uebrig.delete(tag);
  }
  const zuletzt = zuletztTags().filter((x) => z.tags[x]);
  const gruppen = (zuletzt.length ? ["zuletzt"] : []).concat(
    ["haeufig"], Object.keys(TAG_GRUPPEN), uebrig.size ? ["rest"] : []);
  let treffer = 0;
  for (const g of gruppen) {
    const tags = (g === "zuletzt" ? zuletzt
                  : g === "haeufig" ? FREQUENT
                  : g === "rest" ? [...uebrig].sort()
                  : TAG_GRUPPEN[g]).filter((x) => z.tags[x] && passt(x));
    if (!tags.length) continue;
    treffer += tags.length;
    const offen = suche ? true
      : z.kontextOffen.has(g);
    // `aufgeklappt` und NICHT `offen`: die Klasse `.offen` gehoert der roten
    // Warnbox fuer nicht zugeordnete Platzhalter und traegt einen Rand, den der
    // Gruppenkopf sonst still miterbte.
    const kopfKnopf = el("button",
                         "gruppenkopf" + (offen ? " aufgeklappt" : ""));
    kopfKnopf.type = "button";
    kopfKnopf.setAttribute("aria-expanded", String(offen));
    kopfKnopf.dataset.gruppe = g;
    const pfeil = el("span", "pfeil");
    pfeil.append(zeichenSinnbild(offen ? "hoch" : "runter", KNOPFBILDER));
    kopfKnopf.append(document.createTextNode(
      g === "haeufig" ? st.haeufig : g === "zuletzt" ? st.zuletzt
        : ((st.gruppen || {})[g] || g)), pfeil);
    kopfKnopf.addEventListener("click", (e) => {
      e.stopPropagation();
      if (suche) return;
      if (offen) z.kontextOffen.delete(g);
      else z.kontextOffen.add(g);
      // Der Kopf bleibt unter der Maus: vorher seine
      // Lage merken, neu zeichnen, und den Rollbereich so stellen, dass der
      // Kopf wieder genau dort steht. Sonst begann die neue Liste bei
      // `scrollTop = 0`, und alles sprang.
      const vorher = kopfKnopf.getBoundingClientRect().top;
      const rollVorher = rollen.scrollTop;
      // Neu zeichnen an derselben Stelle — das Menue bleibt, wo es ist. Der
      // vierte Wert haelt die Lage fest.
      zeichneKontext(x, y, lage, true);
      const neuRollen = menu.querySelector(".tagrollen");
      const neuKopf = neuRollen && neuRollen.querySelector(
        '.gruppenkopf[data-gruppe="' + g + '"]');
      if (neuRollen && neuKopf) {
        neuRollen.scrollTop = rollVorher;
        neuRollen.scrollTop += neuKopf.getBoundingClientRect().top - vorher;
      }
    });
    rollen.append(kopfKnopf);
    if (offen) for (const tag of tags) rollen.append(eintrag(tag));
  }
  if (suche && !treffer) rollen.append(el("p", "keintreffer", st.keinTreffer));

  // Erst zeigen, dann einpassen — die Hoehe steht vorher nicht fest.
  menu.hidden = false;

  // Beim Aufklappen bewegt sich nichts. Zwei Ursachen, beide hier behandelt:
  //
  // 1. Die BREITE. Der Kasten misst sich an seinem Inhalt (`min-width`
  //    15.625rem bis `max-width` 18.75rem), und die Rubrikeintraege tragen
  //    laengere Bezeichnungen als die haeufigen. Deshalb steht die Breite
  //    fest, sobald das Menue offen ist.
  // 2. Die LAGE. `Math.min(x, innerWidth - breite - 8)` haelt den Kasten im
  //    Fenster — richtig beim Oeffnen, falsch beim Neuzeichnen: mit einer
  //    geaenderten Breite rutschte er mit.
  if (lageBehalten && z.kontextLage) {
    menu.style.left = z.kontextLage.x + "px";
    menu.style.top = z.kontextLage.y + "px";
    return;
  }
  menu.style.left = "0px";
  menu.style.top = "0px";
  menu.style.width = "";
  const r = menu.getBoundingClientRect();
  // Die Breite festnageln, BEVOR eine Rubrik sie veraendern kann — und zwar
  // auf die GROESSTE zulaessige, nicht auf die gerade gemessene. Sonst kuerzten
  // die laengeren Rubrikbezeichnungen mit Auslassungspunkten, obwohl Platz da
  // waere. Die Zahl kommt aus dem CSS — eine Quelle.
  const hoechst = parseFloat(getComputedStyle(menu).maxWidth);
  menu.style.width = (Number.isFinite(hoechst) ? hoechst
                                               : Math.ceil(r.width)) + "px";
  // NACH dem Festnageln neu messen, sonst ragte der breitere Kasten rechts
  // aus dem Fenster.
  const r2 = menu.getBoundingClientRect();
  const bx = Math.min(x, window.innerWidth - r2.width - 8);
  const by = Math.min(y, window.innerHeight - r2.height - 8);
  z.kontextLage = { x: Math.max(8, bx), y: Math.max(8, by) };
  menu.style.left = z.kontextLage.x + "px";
  menu.style.top = z.kontextLage.y + "px";
  // Mit der Maus gleich lostippen. Auf dem Handy nicht: dort schoebe die
  // Tastatur das halbe Menue aus dem Bild.
  if (typeof matchMedia === "function"
      && matchMedia("(pointer: fine)").matches) {
    feld.focus({ preventScroll: true });
  }
}

/* Pflicht-Tag der IT (seit 2.9.0): die Maske bleibt, auch von Hand. Der
 * Knopf «Entfernen» hob sie sonst ohne Rueckfrage auf, obwohl Einstellungen
 * und Server sie sperren (Gegenpruefung 8.12.2026, B10). */
function istPflicht(ph) {
  const liste = vorgaben().pflicht_tags || [];
  return liste.includes(typOf(ph));
}

async function handlungEntfernen(lage) {
  if (istPflicht(lage.ph)) {
    kontextSchliessen();
    return;
  }
  const meta = z.tags[typOf(lage.ph)] || {};
  // Bei besonders schuetzenswerten Daten nachfragen. Der Server verlangt
  // dieselbe Bestaetigung fuer `ohne` und die Vorlieben — von Hand darf sie
  // nicht fehlen, sonst ist sie ueber diesen Weg umgangen.
  if (meta.bspd && !(await frage(t().bspdWeg.replace("{}",
      typOf(lage.ph))))) {
    kontextSchliessen();
    return;
  }
  const vorher = { ...z.antwort, woerterbuch: { ...z.antwort.woerterbuch } };
  if (maskeEntfernen(lage.ph)) {
    z.entfernt = { ph: lage.ph, vorher: vorher, antwort: z.antwort, stand: z.antwort.maskiert };
    zeichne();
  }
  kontextSchliessen();
}

/* «Zuletzt verwendet» (seit 25.11.2026): die fuenf zuletzt gesetzten Tags
 * ganz oben im Menue. Gemerkt werden nur Tagnamen, nie ein Wert, im
 * SITZUNGSspeicher (seit 2.5.1): der Katalog sagt «bis zum Neustart», und im
 * dauerhaften Speicher blieb etwa RELIGION liegen (Gegenpruefung 28.11.2026).
 * Fehlt er, ist die Gruppe eben leer.
 */
const ZULETZT_SPEICHER = "maschera.zuletztTags";
function zuletztTags() {
  try {
    const roh = JSON.parse(window.sessionStorage.getItem(ZULETZT_SPEICHER) || "[]");
    return Array.isArray(roh) ? roh.filter((x) => typeof x === "string").slice(0, 5) : [];
  } catch (e) { return []; }
}
function zuletztMerken(tag) {
  const neu = [tag].concat(zuletztTags().filter((x) => x !== tag)).slice(0, 5);
  try { window.sessionStorage.setItem(ZULETZT_SPEICHER, JSON.stringify(neu)); }
  catch (e) { /* kein Speicher: die Gruppe bleibt leer */ }
}

async function handlungTag(lage, tag, meta) {
  if (meta.bspd && !lage.ph
      && !(await frage(t().bspdSetzen.replace("{}", tag)))) {
    kontextSchliessen();
    return;
  }
  const ok = lage.ph ? tagWechseln(lage.ph, tag)
                     : wertMaskieren(lage.wort, tag);
  if (ok) { zuletztMerken(tag); zeichne(); }
  kontextSchliessen();
}

export { auswahlOderWort, handlungEntfernen, istPflicht, kontextSchliessen, pruefePlatzhalter,
        schreibfeld, zeichneFeldKontext, zeichneKontext, ZULETZT_SPEICHER };
