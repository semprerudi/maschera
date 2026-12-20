/* MASCHERA, Oberflaeche: eigener Rollbalken in den Feldern.
 *
 * Teil von `app/static/js/`; Reihenfolge und Begruendung in `index.html`.
 */
"use strict";

/* EIGENER ROLLBALKEN IN DEN FELDERN (seit 3.0.0-test.28, Meldung 16.12.2026:
 * «Scrollbar im Textfeld drin ist viel zu dünn, das sehen alte Menschen
 * nicht. Mach den 3 mal so breit»).
 *
 * Firefox laesst die Breite des eingebauten Balkens von einer Seite aus nicht
 * aendern, es kennt nur `auto`, `thin` und `none`. Deshalb zeichnet MASCHERA
 * in jedem rollenden Feld der Karten einen eigenen, in jedem Browser gleich,
 * wie die Schiene der Seite (`ansicht.js`). Der eingebaute ist dort aus
 * (`html[data-feldschiene]`), der Text haelt rechts Abstand, der Griff ist
 * 0.75rem breit. Rad, Tastatur und Finger rollen das Feld wie vorher; die
 * Schiene liest nur den Stand, ein Klick springt, Ziehen rollt. Fuer Vorleser
 * ist sie unsichtbar (`aria-hidden`).
 */
const FELD_ROLLER = "#orig, #maskiert, #maskiert-feld, .vokabular-rollen, "
  + ".drei-rumpf, #prompt, #hinaus, #antwort04, #final";
const feldSchienen = new Map();

/* Griff und Lage aus Sichthoehe, Inhaltshoehe, Rollstand und Bahnlaenge.
 * Eine reine Rechnung, damit sie sich ohne Browser pruefen laesst. */
function feldSchieneMass(sicht, hoch, oben, bahn) {
  const rollbar = hoch > sicht + 1;
  if (!rollbar) return { rollbar, griff: bahn, lage: 0 };
  const griff = Math.round(Math.max(32, Math.min(bahn, bahn * sicht / hoch)));
  const anteil = Math.min(1, Math.max(0, oben / Math.max(1, hoch - sicht)));
  return { rollbar, griff, lage: Math.round((bahn - griff) * anteil) };
}

function feldSchieneBauen(feld) {
  const bahn = document.createElement("div");
  bahn.className = "feldschiene";
  bahn.setAttribute("aria-hidden", "true");
  const griff = document.createElement("i");
  bahn.append(griff);
  const eintrag = { bahn, griff, ziehen: null, polster: null };
  // Wie weit ein Pixel auf der Bahn das Feld rollt.
  const faktor = () => {
    const m = feldSchieneMass(feld.clientHeight, feld.scrollHeight,
                              feld.scrollTop, bahn.clientHeight);
    return Math.max(1, feld.scrollHeight - feld.clientHeight)
      / Math.max(1, bahn.clientHeight - m.griff);
  };
  bahn.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    if (e.target === griff) {
      eintrag.ziehen = { y: e.clientY, oben: feld.scrollTop, f: faktor() };
      bahn.classList.add("zieht");
      if (bahn.setPointerCapture) bahn.setPointerCapture(e.pointerId);
      return;
    }
    // Ein Klick auf die Bahn setzt die Mitte des Griffs an die Stelle.
    const r = bahn.getBoundingClientRect();
    const g = griff.offsetHeight;
    feld.scrollTop = (e.clientY - r.top - g / 2) * faktor();
  });
  bahn.addEventListener("pointermove", (e) => {
    if (!eintrag.ziehen) return;
    const z0 = eintrag.ziehen;
    feld.scrollTop = z0.oben + (e.clientY - z0.y) * z0.f;
  });
  const los = () => { eintrag.ziehen = null; bahn.classList.remove("zieht"); };
  bahn.addEventListener("pointerup", los);
  bahn.addEventListener("pointercancel", los);
  // Das Rad ueber der Schiene rollt das Feld, nicht die Seite.
  bahn.addEventListener("wheel", (e) => {
    e.preventDefault();
    feld.scrollTop += e.deltaY;
  }, { passive: false });
  feld.addEventListener("scroll", () => feldSchieneZeichnen(feld), { passive: true });
  feldSchienen.set(feld, eintrag);
  return eintrag;
}

function feldSchieneZeichnen(feld) {
  const eintrag = feldSchienen.get(feld);
  if (!eintrag) return;
  const { bahn, griff } = eintrag;
  const eltern = feld.offsetParent;
  if (!eltern) { bahn.hidden = true; return; }
  if (bahn.parentNode !== eltern) eltern.append(bahn);
  const st = getComputedStyle(feld);
  // Der Text haelt Abstand zur Schiene: das eigene Polster plus ihre
  // Breite. Erst das eigene messen, dann setzen, und nur, wenn es sich
  // aendert (jedes Setzen kostet ein Layout).
  const breite = bahn.offsetWidth || 20;
  if (eintrag.polster === null) {
    feld.style.paddingRight = "";
    eintrag.polster = parseFloat(getComputedStyle(feld).paddingRight) || 0;
  }
  const soll = Math.round(eintrag.polster + breite) + "px";
  if (feld.style.paddingRight !== soll) feld.style.paddingRight = soll;
  const rand = parseFloat(st.borderRightWidth) || 0;
  const oben = parseFloat(st.borderTopWidth) || 0;
  const hoehe = Math.max(0, feld.clientHeight - 4);
  bahn.style.left = Math.round(feld.offsetLeft + feld.offsetWidth - rand - breite) + "px";
  bahn.style.top = Math.round(feld.offsetTop + oben + 2) + "px";
  bahn.style.height = hoehe + "px";
  const m = feldSchieneMass(feld.clientHeight, feld.scrollHeight, feld.scrollTop, hoehe);
  bahn.hidden = !m.rollbar;
  griff.style.height = m.griff + "px";
  griff.style.transform = "translateY(" + m.lage + "px)";
}

let feldSchienenGeplant = false;
function feldSchienenBald() {
  if (feldSchienenGeplant) return;
  feldSchienenGeplant = true;
  const los = () => {
    feldSchienenGeplant = false;
    for (const feld of feldSchienen.keys()) feldSchieneZeichnen(feld);
  };
  // Bild und Zeitgeber, wer zuerst kommt: ein verdecktes Fenster liefert
  // kein Bild, die Schiene stuende sonst bis zum naechsten still.
  let fertig = false;
  const einmal = () => { if (!fertig) { fertig = true; los(); } };
  if (typeof requestAnimationFrame === "function") requestAnimationFrame(einmal);
  setTimeout(einmal, 50);
}

function feldSchienenEinrichten() {
  const felder = [...document.querySelectorAll(FELD_ROLLER)];
  if (!felder.length) return;
  document.documentElement.setAttribute("data-feldschiene", "1");
  for (const feld of felder) if (!feldSchienen.has(feld)) feldSchieneBauen(feld);
  // Die Knoepfe im Feld rechnen mit der Breite des Balkens (`--rollbalken`):
  // jetzt ist es die Schiene, nicht mehr der eingebaute.
  const probe = feldSchienen.values().next().value.bahn;
  document.body.append(probe);
  document.documentElement.style.setProperty(
    "--rollbalken", (probe.offsetWidth || 20) + "px");
  window.addEventListener("resize", () => {
    for (const e of feldSchienen.values()) e.polster = null;
    feldSchienenBald();
  });
  document.addEventListener("input", feldSchienenBald);
  if (typeof ResizeObserver === "function") {
    const beob = new ResizeObserver(feldSchienenBald);
    for (const feld of felder) beob.observe(feld);
  }
  // Inhalt, den das Skript setzt (maskierter Text, Antwort, Vokabular),
  // meldet kein `input`. Der Beobachter faengt Knoten, eine Runde je
  // Sekunde den Wert eines Textfelds; beides liest nur, wenn etwas zu
  // sehen ist.
  if (typeof MutationObserver === "function") {
    const beob = new MutationObserver(feldSchienenBald);
    for (const feld of felder) {
      beob.observe(feld, { childList: true, subtree: true, characterData: true });
    }
  }
  // Ein Zeitgeber, der sich selbst neu stellt, kein `setInterval`: so
  // stauen sich keine Runden, wenn die Seite beschaeftigt ist.
  const runde = () => {
    if (!document.hidden) feldSchienenBald();
    setTimeout(runde, 1000);
  };
  setTimeout(runde, 1000);
  feldSchienenBald();
}
