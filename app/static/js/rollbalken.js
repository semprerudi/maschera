/* MASCHERA, Oberflaeche: Der eigene Rollbalken der Seite.
 *
 * Marken fuer die Kacheln, Griff, Tastatur; dazu die Messanzeige
 * `?rolltest`.
 */

"use strict";

import { $, el, z } from "./grund.js";
import { gestapelt, vorschauVorgabe } from "./ansicht.js";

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

export { messeRollbalken, schieneEinrichten, seitenEnde, vorschauFolgt };
