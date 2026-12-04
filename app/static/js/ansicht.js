/* MASCHERA, Oberflaeche: Schrittleiste, Zeichnen, Laufanzeige, Springen, Sprache, Maskieren, Ablage und Tastaturweg.
 *
 * Teil von `app/static/js/`; Reihenfolge und Begruendung in
 * `grund.js` und `index.html`.
 */

"use strict";

/* DIE SCHRITTLEISTE (seit 2.0, Entwurf des UX-Architekten).
 *
 * Sie FOLGT dem Ablauf, statt ihn zu steuern: welcher Schritt dran ist, ergibt
 * sich aus dem Zustand — maskiert? uebernommen? Antwort da? zurueckgewandelt?
 * Ein Klick springt zur Kachel.
 */
const SCHRITT_ZIEL = ["b01", "b02", "b03", "b04", "b05"];

/* Der WEITESTE erreichte Stand zaehlt, nicht der erste fehlende. Wer ohne
 * «Übernahme in Prompt» eine Antwort einpflegt, ist trotzdem bei 05 — vorher
 * blieb der Ring an 02 stehen und Schritt 5 ohne Haken (Feedback
 * 20.10.2026).
 */
function schrittJetzt() {
  if (!(z.antwort && z.antwort.maskiert)) return 0;
  if (z.final) return 5;
  if (String(z.antwort04 || "").trim()) return 3;
  if (z.uebernommen) return 2;
  return 1;
}

function schrittAnspringen(i) {
  const ziel = SCHRITT_ZIEL[i];
  // Die Leiste zentriert den ANGETIPPTEN Schritt, bis der Ablauf weiterrueckt.
  z.schrittMitte = i;
  schrittZentrieren(true);
  schrittMitteMarkieren();
  if (gestapelt()) {
    springeZu(ziel);
  }
  const k = $(ziel);
  k.classList.add("blitz");
  setTimeout(() => k.classList.remove("blitz"), 900);
}

const SCHRITTBILDER = { haken: ["M5 12.5 10 17.5 19 7"] };

/* Wo man ist: der angetippte Schritt bekommt einen Rahmen, solange er nicht
 * der aktuelle ist — der traegt seine Pille schon. Ohne den Rahmen stand
 * einspaltig ein Schritt in der Mitte, und nichts sagte, dass er der
 * gemeinte ist (Feedback 18.10.2026). */
function schrittMitteMarkieren() {
  const nav = $("schritte");
  if (!nav) return;
  const jetzt = schrittJetzt();
  (nav.querySelectorAll(".schritt") || []).forEach((b, i) => {
    b.classList.toggle("mitte", z.schrittMitte === i && i !== jetzt);
  });
  // Dieselbe Aussage an der Kachel: angetippt schlaegt aktuell, und der
  // Ring bleibt stehen, bis der Ablauf weiterrueckt (Feedback 20.10.2026).
  const gemeint = Math.min(z.schrittMitte == null ? jetzt : z.schrittMitte,
                           SCHRITT_ZIEL.length - 1);
  SCHRITT_ZIEL.forEach((kennung, i) => {
    const k = $(kennung);
    if (k) k.classList.toggle("amzug", i === gemeint && !z.einpflegenLaeuft);
  });
}

/* Rollmodus der Schrittleiste nur, wenn sie nicht passt (seit 23.10.2026,
 * Feedback 23.10.2026). Gemessen ohne den Mitte-Innenabstand: mit ihm
 * passte sie nie. */
function schritteEinpassen() {
  const nav = $("schritte");
  if (!nav || !nav.classList) return;
  nav.classList.remove("rollt");
  nav.classList.toggle("rollt", nav.scrollWidth > nav.clientWidth + 1);
}

/* Den Schritt in der Mitte der Leiste zeigen — nur wenn sie seitlich rollt
 * (einspaltig). Mittig steht der angetippte, sonst der aktuelle. */
function schrittZentrieren(weich) {
  schritteEinpassen();
  const nav = $("schritte");
  if (!nav || nav.scrollWidth <= nav.clientWidth) return;
  const i = z.schrittMitte == null ? schrittJetzt() : z.schrittMitte;
  const b = (nav.querySelectorAll(".schritt") || [])[Math.min(i, 4)];
  if (!b) return;
  const links = (b.offsetLeft || 0) - ((nav.clientWidth || 0) - (b.offsetWidth || 0)) / 2;
  const ruhig = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (typeof nav.scrollTo === "function") {
    // Weich nur nach einem Tippen. Beim Neuzeichnen sofort: `zeichne()`
    // laeuft waehrend eines Laufs oft hintereinander, und jedes Neuzeichnen
    // brach das Gleiten ab — die Leiste blieb daneben stehen (gemessen).
    nav.scrollTo({ left: links, behavior: weich === true && !ruhig ? "smooth" : "auto" });
  } else {
    nav.scrollLeft = links;
  }
}

function zeichneSchritte() {
  const nav = $("schritte");
  const namen = t().schritte || [];
  const jetzt = schrittJetzt();
  // Rueckt der Ablauf weiter, gilt wieder der aktuelle Schritt als Mitte.
  if (z.schrittZuletzt !== jetzt) { z.schrittMitte = null; z.schrittZuletzt = jetzt; }
  // «Neu» steht vor den Schritten und bleibt beim Neuzeichnen stehen.
  const neu = $("knopf-neu");
  nav.replaceChildren(...(neu ? [neu] : []));
  namen.forEach((wort, i) => {
    const b = el("button", "schritt"
      + (i < jetzt ? " fertig" : i === jetzt ? " jetzt" : "")
      + (i === 2 || i === 3 ? " aussen" : ""));
    b.type = "button";
    if (i === jetzt) b.setAttribute("aria-current", "step");
    // Der Haken als Zeichnung mit kraeftigem Strich: das Schriftzeichen «✓»
    // ging im gruenen Kreis fast unter (Feedback 18.10.2026).
    const nr = el("span", "schritt-nr", i < jetzt ? null : String(i + 1));
    if (i < jetzt) {
      const h = zeichenSinnbild("haken", SCHRITTBILDER);
      h.setAttribute("stroke-width", "3.5");
      nr.append(h);
    }
    b.append(nr, el("span", null, wort));
    b.addEventListener("click", () => schrittAnspringen(i));
    nav.append(b);
    if (i < namen.length - 1) nav.append(el("span", "schritt-pfeil", "→"));
  });
  schrittMitteMarkieren();
  // Die Kachel des aktuellen Schritts traegt `.dran`: gestapelt in einem
  // niedrigen Fenster fuellt sie den Bildschirm allein (seit 2.5).
  SCHRITT_ZIEL.forEach((id, i) => {
    if ($(id)) $(id).classList.toggle("dran", i === jetzt);
  });
  // Nach dem Zeichnen, damit die Masse stimmen — mit `setTimeout` und nicht
  // `requestAnimationFrame`: der haelt in einem verdeckten Fenster an, und die
  // Leiste bliebe dann am falschen Schritt stehen (gemessen).
  setTimeout(() => schrittZentrieren(false), 0);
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
  // Alles, was der Lauf zu sagen hat, steht im Kopf (Feedback 21.10.2026):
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
  // als dritte ist seit 2.1 weg (Feedback 20.10.2026: niemand verstand ihn);
  // zurueck geht es ueber 04.
  const bearbeitet = z.bearbeiten && !!z.antwort;
  $("maskiert").hidden = bearbeitet;
  $("maskiert-feld").hidden = !bearbeitet;
  $("knopf-bearbeiten").disabled = !(z.antwort && z.antwort.maskiert);
  $("knopf-bearbeiten").classList.toggle("aktiv", bearbeitet);
  $("knopf-uebernahme").disabled = !(z.antwort && z.antwort.maskiert);
  $("knopf-uebernahme-vok").disabled = $("knopf-uebernahme").disabled;
  zeichneFinal();
  $("knopf-einpflegen04").disabled =
    !z.antwort04.trim() || !hatWoerterbuch();
  // Seit 2.1 stehen die Leerknoepfe immer da und sind grau, solange nichts
  // zu leeren ist (Feedback 20.10.2026) — ein Knopf, der erscheint und
  // verschwindet, verschiebt seine Nachbarn im Fuss.
  $("knopf-leeren-antwort").disabled = !z.antwort04.trim();
  $("knopf-leeren-orig").disabled = !z.orig.trim();
  $("knopf-leeren-prompt").disabled = !z.prompt.trim();
  $("knopf-herunter-mask").disabled = !(z.antwort && z.antwort.maskiert);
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
  // Der Warnhinweis wird IMMER geschrieben, auch waehrend die
  // Knopfbeschriftung auf «Kopiert» steht. Er haengt am Dienst, nicht am
  // Zustand des Knopfes — genau beim Kopieren geht ja etwas hinaus.
  const warnsatz = s.onlineWarnung.replace("{}", dienstJetzt().name);
  // Seit 2.0 steht hier kurz «Verlaesst dein Geraet» — die Zone, die vorher
  // als Leiste ueber der Spalte stand, gleich neben dem Knopf, der hinaus-
  // schickt. Der lange Satz mit dem Dienst bleibt als Tooltip.
  $("onlinewarnung-text").textContent = s.zoneHinaus;
  $("onlinewarnung").title = warnsatz;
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
  if (!stand || !stand.von) {
    kasten.classList.add("unbestimmt");
    fuellung.style.width = "";
    wort.textContent = st.lWartet;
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
  const anteil = stand.phase === "maskieren" ? 0.96 : roh * MODELLTEIL;
  fuellung.style.width = Math.round(anteil * 100) + "%";

  // «Fenster 9 von 12» ist ehrlich (der einzige Wert, den der Server vorher
  // exakt kennt), sagt dem Anwender aber nichts. Die Zahl bleibt als Tooltip;
  // sichtbar steht der Prozentsatz und, sobald er sich schaetzen laesst, die
  // Restzeit.
  kasten.title = st.lModell
    .replace("{}", stand.schritt).replace("{}", stand.von);

  if (stand.phase === "maskieren") {
    wort.textContent = st.lMaskieren;
    return;
  }

  // Die Restzeit erst ab dem ZWEITEN beobachteten Fenster. Aus einem
  // einzigen Messpunkt laesst sich keine Geschwindigkeit ableiten — was dann
  // dastuende, waere geraten.
  const jetzt = (window.performance || Date).now();
  if (!z.laufMessung || z.laufMessung.schritt > stand.schritt) {
    z.laufMessung = { zeit: jetzt, schritt: stand.schritt };
  }
  const fenster = stand.schritt - z.laufMessung.schritt;
  const verstrichen = jetzt - z.laufMessung.zeit;
  let text = Math.round(anteil * 100) + " %";
  if (fenster >= 1 && verstrichen > 0) {
    const jeFenster = verstrichen / fenster;
    const rest = jeFenster * Math.max(0, stand.von - stand.schritt);
    if (rest >= 500) text += " · " + st.lRest.replace("{}", restWort(rest));
  }
  wort.textContent = text;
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

function laufAus() {
  clearTimeout(z.fortschrittUhr);
  z.fortschrittUhr = null;
  z.laufMessung = null;
  $("lauf").hidden = true;
  $("lauf").classList.remove("unbestimmt");
  $("lauf-fuellung").style.width = "";
}

/* Ein Zeitgeber, der sich SELBST neu stellt — kein `setInterval`. Ist der
 * Server beschaeftigt, staut ein Intervall die Anfragen auf, und die
 * Anzeige haengt der Rechnung hinterher, die sie beschreibt.
 */
async function fortschrittHolen() {
  if (!z.laeuft) return;
  try {
    const a = await fetch("/api/fortschritt");
    // Nach JEDEM `await` neu fragen, ob noch gelaufen wird. Zwischen dem
    // Absenden und der Antwort kann der Lauf zu Ende sein.
    if (a.ok && z.laeuft) laufAnzeigen(await a.json());
  } catch (e) { /* das Maskieren laeuft weiter; nur die Anzeige nicht */ }
  if (z.laeuft) z.fortschrittUhr = setTimeout(fortschrittHolen, 250);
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

/* --- Gestapelte Ansicht -------------------------------------------------
 *
 * Dieselben Grenzen wie im CSS, und dieselbe Einheit: `em` misst die
 * Schrift des BROWSERS, nicht `--skala`. Stuenden hier Pixel und dort `em`,
 * liefen Anzeige und Verhalten bei jedem Schriftwechsel auseinander.
 */
/* Die Grenze liegt seit 2.0 bei 81.24em (rund 1300 px): darunter stuenden
 * die drei Karten so schmal, dass das Vokabular seitlich rollte und 03
 * umbrach (Feedback des Anwenders, 18.10.2026). Vorher 59.99em. */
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

function springeZu(kennung) {
  // Wer springt, will die Kachel im Raster sehen: eine vergroesserte geht
  // zuerst zurueck an ihren Platz.
  if (z.gross && z.gross !== kennung) kachelGross(null);
  if (!gestapelt()) return;
  const ziel = $(kennung);
  const rollen = rollBehaelter();
  if (!ziel || !rollen) return;

  // Wohin? Der Abstand des Ziels zum oberen Rand des Rollbehaelters, auf
  // dessen aktuellen Stand gerechnet. `scrollIntoView` waere kuerzer, aber
  // dann gehoert die Bewegung dem Browser.
  const ruhig = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (ruhig || typeof requestAnimationFrame !== "function") {
    ziel.scrollIntoView({ behavior: "auto", block: "start" });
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
  // Kachelkopf hinter ihr (Feedback 18.10.2026). Dazu ein Luftraum, damit
  // der obere Rand der Kachel samt Ecken sichtbar bleibt.
  const klebt = (el) => el && getComputedStyle(el).position === "sticky"
    ? el.getBoundingClientRect().height : 0;
  const kopf = $("kopfzeile");
  const leiste = $("schritte");
  const luft = klebt(leiste)
    ? parseFloat(getComputedStyle(document.documentElement).fontSize) * 0.75
    : 0;
  const verdeckt = klebt(kopf) + klebt(leiste) + luft;
  const nach = von + ziel.getBoundingClientRect().top - obenIm - verdeckt;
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

/* Das Vokabular steht seit 2.1 auch einspaltig immer offen (Feedback
 * 20.10.2026): das Auf- und Zuklappen war ein Handgriff mehr, und zugeklappt
 * sah niemand, was maskiert ist. */

/* Die Beschriftung des Sendeknopfes: der Dienstname FETT, damit man sieht,
 * wohin es geht.
 *
 * Zusammengesetzt aus Knoten, nicht mit `innerHTML`. Der Dienstname kommt
 * aus den Einstellungen, also vom Server; ein eigener Dienst heisst, was
 * der Anwender tippt, und das darf kein Markup werden. `tests/test_app.py`
 * zaehlt die `innerHTML`-Stellen.
 */
/* Jeder Knopf, der ein Zeichen UND ein Wort traegt, bekommt sein Wort auch
 * als Tooltip: wird ein Fuss eng, blendet das CSS die Beschriftungen aus,
 * und ohne Tooltip waere der Knopf stumm.
 *
 * Eigene Titel werden nicht ueberschrieben: am Speichern-Knopf steht eine
 * Warnung ueber Vorlagen im Klartext. Deshalb die Marke `data-autotitel` —
 * was diese Funktion gesetzt hat, darf sie ueberschreiben, alles andere
 * nicht.
 */
function knopfTitelSetzen() {
  for (const knopf of document.querySelectorAll("button")) {
    if (!knopf.querySelector || !knopf.querySelector("svg")) continue;
    const wort = String(knopf.textContent || "").trim();
    if (!wort) continue;
    const eigen = knopf.getAttribute("title");
    if (eigen && knopf.getAttribute("data-autotitel") !== "1") continue;
    knopf.setAttribute("title", wort);
    knopf.setAttribute("data-autotitel", "1");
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
  // Jeder neue Lauf nimmt die Uebernahme zurueck. Sonst stuende in der
  // dritten Spalte der Text von VORHIN, waehrend links schon ein anderes
  // Dokument liegt — und was dort steht, ist genau das, was hinausgeht.
  z.uebernommen = false;
  zeichne();
  $("fehler").replaceChildren();
  laufAnzeigen(null);
  // Schon jetzt springen, nicht erst am Ende. Der Balken steht ueber dem
  // Textfeld von 02; wer untereinander arbeitet, saehe ihn sonst gar nicht.
  // So steht der Kasten still da, und der Balken laeuft sichtbar darin.
  handlungSprung("b02");
  fortschrittHolen();
  try {
    z.antwort = await maskiere(z.orig);
    // Der Server fasst Leerzeilen zusammen (seit 2.7.0, `core/textform.py`).
    // 01 zeigt danach denselben Text, auf den sich das Ergebnis bezieht.
    if (z.antwort && typeof z.antwort.original === "string"
        && z.antwort.original !== z.orig) {
      z.orig = z.antwort.original;
      $("orig").value = z.orig;
    }
    z.bearbeiten = false;
    z.vokMeldung = null;
    // Beim ersten Ergebnis die Bedienung erklaeren (seit 25.11.2026).
    if (!markeGesetzt("anleitung")) z.anleitungFaellig = true;
  } catch (e) {
    z.antwort = null;
    z.bearbeiten = false;
    $("fehler").append(el("p", "fehler-text", fehlerText(e)));
    // Die uebrigen Hinweise darunter — etwa der Balken «ohne Modell», der
    // beim leeren Befund doppelt zaehlt.
    for (const h of (e.hinweise || [])) {
      // Ein Hinweis, der die Fehlerzeile wiederholt, gehoert nicht ein zweites
      // Mal darunter. Verglichen wird der SCHLUESSEL, nicht der Satz — so trifft
      // es auch nach einem Sprachwechsel zu. Der Textvergleich bleibt als zweiter
      // Weg: ein Server ohne Schluessel schickt nur Saetze.
      if (e.schluessel && hinweisSchluessel(h) === e.schluessel) continue;
      if ((h && h.text) === e.message || h === e.message) continue;
      if (z.zustand && z.zustand.ohne_modell
          && hinweisSchluessel(h) === "ohne_modell") {
        continue;
      }
      $("fehler").append(el("p", "hinweis", hinweisText(h)));
    }
  } finally {
    z.laeuft = false;
    laufAus();
    zeichne();
    // Eine Sekunde spaeter, nicht sofort (Feedback 25.11.2026): sonst legte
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
    // Hier wird nicht gesprungen. Der Sprung VOR dem Lauf setzt den Kasten
    // bereits an seinen Platz. Wer den maskierten Text ansieht, korrigiert
    // darin — eine Bewegung in dem Augenblick naehme ihm die Stelle weg, an der
    // er gerade ist. Im Fehlerfall steht dort die Meldung, und weggerollt
    // laese sie niemand.
  }
}

async function ablegen(datei) {
  // Ablegen liest EIN und maskiert NICHT. Maskieren ist die Handlung, um
  // die es hier geht; sie hat einen eigenen Knopf, weil sie eine Entscheidung
  // ist.
  if (z.laeuft) return;
  z.laeuft = true;
  zeichne();
  $("fehler").replaceChildren();
  try {
    const d = await liesDatei(datei);
    z.orig = d.original || "";
    $("orig").value = z.orig;
    // Was vorher da war, gehoert nicht zu diesem Text.
    z.antwort = null;
    z.bearbeiten = false;
    z.vokMeldung = null;
    // Hinweise des Lesers — mehrere Nachrichten in einer Mailbox, eine
    // ungewoehnliche Kodierung — gehoeren angezeigt, auch wenn das Lesen
    // geglueckt ist. Sie sind kein Fehler, aber sie aendern, was in
    // Spalte 1 steht.
    for (const h of (d.hinweise || [])) {
      $("fehler").append(el("p", "hinweis", hinweisText(h)));
    }
  } catch (e) {
    $("fehler").append(el("p", "fehler-text", fehlerText(e)));
    for (const h of (e.hinweise || [])) {
      // Dieselbe Doppelung wie beim Maskieren, siehe dort.
      if (e.schluessel && hinweisSchluessel(h) === e.schluessel) continue;
      if ((h && h.text) === e.message || h === e.message) continue;
      $("fehler").append(el("p", "hinweis", hinweisText(h)));
    }
  } finally {
    z.laeuft = false;
    zeichne();
  }
}

/* Tab folgt dem Arbeitsweg, nicht den Spalten (Feedback
 * 28.10.2026). Im Quelltext steht 05 unter 01 in derselben Spalte, und Tab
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
const ARBEITSWEG = [
  "orig", "knopf-maskieren",
  "maskiert", "maskiert-feld", "knopf-uebernahme", "knopf-uebernahme-vok",
  "knopf-vorlagen", "prompt", "knopf-senden",
  "antwort04", "knopf-einpflegen04",
  "final", "knopf-final-kopieren",
  "knopf-neu", "knopf-neu-unten",
];
// Die Stelle einer Kachel auf dem Weg. «Neu» steht vor den Schritten (seit
// 25.11.2026), kommt im Weg aber weiter zuletzt: zuerst wird gearbeitet.
const WEGRANG = { b01: 1, b02: 2, bvok: 2, b03: 3, b04: 4, b05: 5 };
const WEGENDE = new Set(["knopf-neu", "knopf-neu-unten"]);

function bedienbar(k) {
  return !!k && !k.disabled && !k.hidden && !(k.tabIndex < 0)
    && k.getClientRects().length > 0;
}

function wegRang(k) {
  if (WEGENDE.has(k.id)) return 6;
  const b = k.closest(".bereich");
  return (b && WEGRANG[b.id]) || 0;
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
const DIALOGE = ["frage", "einst", "willkommen"];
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
  if ($("raster").contains(ziel)) {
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
