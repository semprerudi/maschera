/* MASCHERA, Oberflaeche: Die Horcher (`verbinde()`), grosse Kachel, Einpflegen, Leeren und Neu.
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`.
 */

"use strict";

import { $, BEISPIEL, DIENSTE, el, fehlerText, frage, frageSchliessen, laufBeenden, meldungsZeile,
  neuladenErlauben, neuladenErlaubt, setzeRegeln, t, themaAnwenden, warnungText, z, zurueckwandeln } from "./grund.js";
import { KNOPFBILDER, zeichenSinnbild } from "./sinnbilder.js";
import { protokoll } from "./meldung.js";
import { ausgehend, auswahlOderWort, finalText, kontextSchliessen, pruefePlatzhalter, rolltUm,
  schreibfeld, tippWeg, zeichneFeldKontext, zeichneHinweise, zeichneKontext, zeichneMaskiert,
  zeichneVokabular, ZULETZT_SPEICHER } from "./kontext.js";
import { adresseGeaendert, antwortEinfuegen, antwortUebernehmen, befundeLeeren, befundFuer,
  dienstJetzt, einstellungenAbbrechen, einstellungenOeffnen, einstellungenSchliessen,
  einstFiltern, einstMomentaufnahme, feldMarkieren, gesendeteDienste, GROESSEN, kannNeuStarten,
  merkeFenster, regelnSchalterZeigen, schluesselKopieren, schnittstelleSetzen, schriftAnwenden,
  SCHRIFTEN, sichereEinstellungen, THEMEN, vorlagenAuf, vorlageNehmen, vorlagenMenuSetzen,
  vorlageSpeichern, zeichneDienstliste, zeichnePruefknopf } from "./einstellungen.js";
import { ablageFernMass, ablageGrossAuf, ablageGrossZu, ablageOben, burgerAuf,
  dienstOeffnenAlsVerweis, dienstUeberVerweis, hintergrundSchliesst, imEigenenFenster,
  seiteSchliessen, zeichneDienstmenu, ZIEH_NETZ_MS } from "./menue.js";
import { ansichtWaehlen, dokumentHerunter, fokusOhneSprung, kiSperreZeigen, laufen,
  pfeilWeg, reiterWaehlen, reiterZeigen, rollBehaelter, schieneEinrichten, schrittMitteMarkieren,
  sendeBeschriftung, spracheWaehlen, springeZu, tabWeg, verlaufGefolgt, vorschauFolgt,
  vorschauVorgabe, warteAbbrechen, zeichne } from "./ansicht.js";
import { textHerunter, vokabularEinlesen, vokabularSichern } from "./vokabular.js";
import { ablegenAlle, dateiZurueck } from "./dateien.js";
import { anleitungAusrichten, anleitungBlaettern, anleitungSchliessen, anlSeiten,
  fussEinpassenBald, markeSetzen, suchStand, tagsMerken, willkommenBlaettern, willkommenNummern,
  willkommenSchliessen } from "./start.js";

/* Bei offenem Tagmenue rollt der Finger nur seine Liste, nie die Seite
 * dahinter. Der Zuhoerer haengt NUR, solange das Menue offen ist, und nimmt
 * sich danach selbst weg: ein dauernder Zuhoerer mit
 * `passive: false` laesst Firefox bei jeder Fingerbewegung auf die Seite
 * warten, und die klebende Kopfzeile hinkte hinterher. */
function tagmenuWisch(e) {
  const menu = $("kontext");
  if (!menu || menu.hidden || !menu.classList.contains("tagmenu")) {
    document.removeEventListener("touchmove", tagmenuWisch, { passive: false });
    return;
  }
  const rollen = menu.querySelector(".tagrollen");
  if (rollen && rollen.contains(e.target)) return;
  e.preventDefault();
}
function tagmenuWischAn() {
  // Zweimal angemeldet zaehlt einmal: derselbe Zuhoerer, dieselben Optionen.
  document.addEventListener("touchmove", tagmenuWisch, { passive: false });
}

function verbinde() {
  // Die Knoepfe stehen im HTML, nicht hier. Uebersetzt wird ueber
  // `textContent` auf den Spannen darin — die Regel gegen `innerHTML` soll
  // absolut bleiben, auch fuer feste Zeichenketten.

  $("orig").addEventListener("input", (e) => {
    z.orig = e.target.value;
    zeichne();
  });
  $("knopf-maskieren").addEventListener("click", () => laufen());
  // Ctrl+Enter (Mac: Cmd+Enter) loest den Hauptknopf des Felds aus (seit 3.1.0).
  for (const [feld, knopf] of [["orig", "knopf-maskieren"], ["antwort04", "knopf-einpflegen04"]]) {
    $(feld).addEventListener("keydown", (e) => {
      if (e.key !== "Enter" || !(e.ctrlKey || e.metaKey) || e.isComposing) return;
      e.preventDefault();
      if (!$(knopf).disabled) $(knopf).click();
    });
  }
  // «Beispiel» beginnt von vorne wie «Neu» (seit 2.1, Feedback
  // 20.10.2026): dieselbe eine Frage, dann ALLES leer und das Beispiel in 01.
  // Vorher blieben Prompt, Uebernahme, Antwort und Ergebnis stehen, und
  // nach der naechsten Uebernahme waren gleich alle fuenf Schritte erledigt.
  $("knopf-beispiel").addEventListener("click", async () => {
    if (!(await neuOk())) return;
    allesLeeren();
    z.orig = BEISPIEL[z.sprache] || BEISPIEL.de;
    $("orig").value = z.orig;
    zeichne();
    handlungSprung("b01");
  });
  // EIN Ablauf, mehrere Einstiege — der Knopf unten in 05, der oben in 01
  // und die Wortmarke tun dasselbe, samt Rueckfrage. Zwei Wege zu derselben
  // Handlung driften auseinander, und dann fragt der eine nach und der
  // andere nicht — bei einem Knopf, der ein Woerterbuch wegwirft, ist das die
  // teure Richtung.
  for (const kennung of ["knopf-neu", "knopf-neu-unten", "knopf-neu-oben", "knopf-marke"]) {
    $(kennung).addEventListener("click", async () => {
      if (!(await neuOk())) return;
      allesLeeren();
      zeichne();
      handlungSprung("b01");
    });
  }
  $("knopf-kopieren").addEventListener("click", async () => {
    if (!z.antwort) return;
    try {
      await navigator.clipboard.writeText(z.antwort.maskiert || "");
      $("kopieren-text").textContent = t().kopiert;
      setTimeout(() => { $("kopieren-text").textContent = t().kopieren; },
                 1400);
    } catch (e) { /* Zwischenablage verweigert */ }
  });

  $("knopf-kopieren-orig").addEventListener("click", async () => {
    if (!z.orig.trim()) return;
    try {
      await navigator.clipboard.writeText(z.orig);
      $("kopieren-orig-text").textContent = t().kopiert;
      setTimeout(() => {
        $("kopieren-orig-text").textContent = t().kopieren;
      }, 1400);
    } catch (e) { /* Zwischenablage verweigert */ }
  });

  $("datei").addEventListener("change", async (e) => {
    // Kopieren: `value = ""` leert die Liste, bevor alle gelesen sind.
    const d = [...(e.target.files || [])];
    if (!d.length || !(await verwerfenOk())) { e.target.value = ""; return; }
    ablegenAlle(d);
    e.target.value = "";
  });

  const ablage = $("ablage");
  ablage.addEventListener("dragover", (e) => {
    e.preventDefault(); ablage.classList.add("drueber");
  });
  ablage.addEventListener("dragleave", () => {
    ablage.classList.remove("drueber");
  });
  const ablageGross = $("ablage-gross");
  ablageGross.addEventListener("dragover", (e) => {
    e.preventDefault(); ablageGross.classList.add("drueber");
  });
  ablageGross.addEventListener("dragleave", () => {
    ablageGross.classList.remove("drueber");
  });
  ablage.addEventListener("drop", abgelegt);
  ablageGross.addEventListener("drop", abgelegt);
  async function abgelegt(e) {
    e.preventDefault(); ablage.classList.remove("drueber");
    ablageGross.classList.remove("drueber");
    schleierAus();
    const d = [...((e.dataTransfer && e.dataTransfer.files) || [])];
    if (d.length) {
      if (await verwerfenOk()) ablegenAlle(d);
      return;
    }
    // Apple Mail & Co. liefern ein Versprechen statt einer Datei. Kein
    // stilles Nichts: sagen, was zu tun ist, und welche Dateien gehen. Die
    // Typen der Quelle stehen seit 3.0.0 im Protokoll, nicht mehr in
    // der Meldung: fuer den Anwender sagten sie nichts.
    const typen = Array.prototype.slice.call(
      (e.dataTransfer && e.dataTransfer.types) || []).join(", ");
    protokoll("ablage_ohne_datei", { typen });
    $("fehler").replaceChildren(meldungsZeile("fehler-text", () => t().drop_ohne_datei));
  }

  // ZWEI Dinge auf der ganzen Seite, nicht nur auf der Flaeche.
  //
  // Erstens: wer eine Datei ueber das Fenster zieht, sieht, WOHIN sie gehoert
  // — die Seite dunkelt ab, die Ablageflaeche bleibt hell.
  //
  // Zweitens, und das ist kein Schmuck: ohne `preventDefault` auf dem
  // Dokument OEFFNET der Browser die abgelegte Datei und ersetzt damit die
  // Oberflaeche. Im eigenen Fenster gibt es dann keine Adresszeile, um
  // zurueckzukommen — und ein ungespeichertes Woerterbuch waere weg.
  //
  // Kein Zaehlen von dragenter/dragleave: beim Wechsel zwischen Kindelementen
  // feuert `dragleave` NACH dem `dragenter` des neuen Ziels, und der Schleier
  // flackert. Stattdessen haelt ein Zeitgeber ihn, solange `dragover`
  // nachkommt — waehrend des Ziehens etwa alle 100 ms.
  const traegtDatei = (e) => {
    const t = e.dataTransfer && e.dataTransfer.types;
    if (!t) return false;
    return Array.prototype.indexOf.call(t, "Files") !== -1;
  };
  function schleierAus() {
    clearTimeout(z.ziehUhr); z.ziehUhr = null;
    $("ziehschleier").hidden = true;
    document.body.classList.remove("zieht", "zieht-fern");
    ablageGrossZu();
    $("ablage-fern").hidden = true;
    $("ablage-fern").classList.remove("drueber");
  }
  // Steht 01 nicht im Bild, erscheint die Ablage in der Mitte des Fensters. Weiter unten abgelegt heisst: neu beginnen.
  function erstesImBild() {
    // Seit 3.0.0: gezaehlt wird, was von Zeile und Textfeld unter
    // Kopfzeile und Schrittleiste noch zu sehen ist. Weniger als 160 px,
    // und die ferne Ablage uebernimmt.
    const r = $("rumpf01").getBoundingClientRect();
    const oben = Math.max(ablageOben(), $("ablagezeile").getBoundingClientRect().top);
    return Math.min(r.bottom, window.innerHeight) - oben >= 160;
  }
  const fern = $("ablage-fern");
  fern.addEventListener("dragover", (e) => {
    e.preventDefault(); fern.classList.add("drueber");
  });
  fern.addEventListener("dragleave", () => fern.classList.remove("drueber"));
  // Eine Datei irgendwo ausserhalb der Flaeche von 01: EIN Ablauf mit
  // «Neu», samt derselben Rueckfrage, dann oben einlesen.
  async function neuMitDatei(d) {
    if (!(await neuOk())) return;
    allesLeeren();
    zeichne();
    handlungSprung("b01");
    ablegenAlle(d);
  }
  // ⚠️ SEIT 23.10.2026: das Ende sagen die Ereignisse, nicht eine kurze Uhr.
  // Bis dahin schloss alles nach 250 ms ohne `dragover`. Ruht die Maus,
  // feuern Browser `dragover` aber nur noch etwa alle 350 ms (±200), und
  // die grosse Ablage fiel unter einer still gehaltenen Datei zusammen. Jetzt schliessen `drop`, `dragend` und das
  // Verlassen des Fensters; die Uhr ist nur noch das Netz, wenn keines
  // davon kommt, und laeuft ueber der Ablage gar nicht.
  document.addEventListener("dragover", (e) => {
    if (!traegtDatei(e)) return;
    e.preventDefault();
    $("ziehschleier").hidden = false;
    document.body.classList.add("zieht");
    // Nur EINE Ablage: stand 01 halb unter der
    // Kopfzeile, wuchs die grosse dort und die ferne erschien zusaetzlich.
    // Ist 01 nicht im Bild, bleibt die grosse zu.
    fern.hidden = erstesImBild();
    document.body.classList.toggle("zieht-fern", !fern.hidden);
    if (fern.hidden) ablageGrossAuf(); else ablageGrossZu();
    if (!fern.hidden) {
      $("ablage-fern-text").textContent = t().dropFern;
      ablageFernMass(fern);
    }
    clearTimeout(z.ziehUhr);
    const ueberAblage = e.target && ($("ablage-gross").contains(e.target)
                                     || fern.contains(e.target));
    if (!ueberAblage) z.ziehUhr = setTimeout(schleierAus, ZIEH_NETZ_MS);
  });
  document.addEventListener("dragleave", (e) => {
    // Nur das Verlassen des FENSTERS: dann gibt es kein Ziel mehr, und die
    // Maus steht am oder ausserhalb des Randes. Ein Wechsel zwischen zwei
    // Elementen der Seite traegt ein Ziel und schliesst nichts.
    if (e.relatedTarget) return;
    const x = e.clientX, y = e.clientY;
    if (x <= 0 || y <= 0 || x >= window.innerWidth || y >= window.innerHeight) {
      schleierAus();
    }
  });
  document.addEventListener("dragend", schleierAus);
  document.addEventListener("drop", (e) => {
    // Nie den Browser die Datei oeffnen lassen. Auf der Flaeche von 01 hat
    // `abgelegt` schon gehandelt; ueberall sonst beginnt eine Datei neu
    // (seit 2.10.0).
    const ziel = e.target;
    if (ziel && ($("ablage").contains(ziel) || $("ablage-gross").contains(ziel))) return;
    e.preventDefault();
    schleierAus();
    const d = [...((e.dataTransfer && e.dataTransfer.files) || [])];
    if (d.length) neuMitDatei(d);
  });

  for (const knopf of document.querySelectorAll("[data-sprache]")) {
    knopf.addEventListener("click", () => spracheWaehlen(knopf.dataset.sprache));
  }
  $("sprachwahl").addEventListener("change",
                                   (e) => spracheWaehlen(e.target.value));

  zeichneDienstmenu();

  // Rechtsklick auf den maskierten Text. Zwei Faelle: auf einem Platzhalter
  // — dann geht es um eine bestehende Maske; auf gewoehnlichem Text — dann um
  // ein Wort, das bisher im Klartext steht. Der zweite Fall ist der
  // wichtigere: dort sitzen die Lecks.
  $("maskiert").addEventListener("contextmenu", (e) => {
    if (!z.antwort) return;
    const plakette = e.target.closest && e.target.closest("[data-ph]");
    let lage = null;
    if (plakette && plakette.dataset.ph) {
      lage = { ph: plakette.dataset.ph, quelle: plakette.dataset.quelle };
    } else {
      const wort = auswahlOderWort(e.clientX, e.clientY);
      // Kein Wort gefunden: das Browsermenue durchlassen. Ein unterdruecktes
      // Menue ohne Ersatz waere schlechter als keines.
      if (!wort) return;
      lage = { ph: null, wort: wort };
    }
    e.preventDefault();
    zeichneKontext(e.clientX, e.clientY, lage);
  });

  // Eine Eigenschaft statt einer Liste: jedes Schreibfeld bekommt das Menue,
  // ohne dass jemand daran denkt — Dialog, Regeleditor, Vokabulartabelle,
  // und Vorlagenfeld eingeschlossen.
  //
  // `#maskiert` faellt NICHT darunter: es ist kein Schreibfeld, sondern eine
  // gesetzte Ansicht mit eigenem, reicherem Menue — und es wirkt auf beiden
  // Oberflaechen, weil es die Zwischenablage nie braucht.
  //
  // NUR IM EIGENEN FENSTER. Dort setzt pywebview `NoContextMenu`, und ohne
  // dieses Menue gaebe es keines. Im Browser bleibt das native: 
  //
  //   writeText()  Ausschneiden, Kopieren  geht ueberall mit Benutzergeste
  //   readText()   Einfuegen               Chrome fragt um Erlaubnis,
  //                                        Firefox gibt es der Seite gar nicht
  //
  // Das native Einfuegen ist eine Browserhandlung und kein Aufruf, den eine
  // Seite ausloesen darf — sonst koennte jede Seite mitlesen. Ein eigenes
  // Menue ersetzte im Browser also das einzige Einfuegen, das dort
  // funktioniert, durch eines, das es nicht kann.
  document.addEventListener("contextmenu", (e) => {
    if (!imEigenenFenster()) return;
    const feld = schreibfeld(e.target);
    if (!feld) return;
    e.preventDefault();
    zeichneFeldKontext(e.clientX, e.clientY, feld);
  });

  // Der Schatten unter der Kopfzeile, sobald gerollt ist: gestapelt schiebt
  // sich der Inhalt darunter, und ohne Schatten wirkte die Kante wie ein
  // Seitenanfang.
  const schattenPruefen = () => {
    const gerollt = rollBehaelter().scrollTop > 2;
    $("kopfzeile").classList.toggle("gerollt", gerollt);
    // Untereinander klebt die Schrittleiste unter der Kopfzeile, und der
    // Inhalt verschwindet unter IHR; dort gehoert der Schatten hin (seit
    // 3.0.0). Das CSS waehlt, welcher zeigt.
    $("schritte").classList.toggle("gerollt", gerollt);
  };
  // Beide Roller anhoeren — welcher es ist, haengt an der Breite, und die
  // aendert sich im laufenden Fenster.
  $("raster").addEventListener("scroll", schattenPruefen);
  window.addEventListener("scroll", schattenPruefen);
  window.addEventListener("resize", schattenPruefen);
  // Die Schrittleiste klebt untereinander direkt unter der Kopfzeile — dafuer
  // braucht das Blatt deren Hoehe, und die aendert sich mit Schrift und Breite.
  // Dazu die Hoehe der Schrittleiste: aus beiden rechnet `--kachel-frei`,
  // wie hoch eine Kachel gestapelt sein darf (seit 2.5).
  const kopfMessen = () => {
    const wurzel = document.documentElement.style;
    wurzel.setProperty("--kopfhoehe", $("kopfzeile").offsetHeight + "px");
    if ($("schritte")) {
      wurzel.setProperty("--schritthoehe", $("schritte").offsetHeight + "px");
    }
    // Die Fusszeile: untereinander passt die Karte samt ihr ins Bild (seit
    // 3.0.0); sie bricht je Sprache anders um.
    if ($("fusszeile")) {
      wurzel.setProperty("--fusshoehe", $("fusszeile").offsetHeight + "px");
    }
  };
  window.addEventListener("resize", kopfMessen);
  // Die Schrittleiste wird erst nach dem Start gezeichnet und aendert ihre
  // Hoehe mit der Sprache; ein `resize` des Fensters kommt dabei nicht.
  if (typeof ResizeObserver === "function" && $("schritte")) {
    new ResizeObserver(kopfMessen).observe($("schritte"));
    if ($("fusszeile")) new ResizeObserver(kopfMessen).observe($("fusszeile"));
  }
  window.addEventListener("resize", fussEinpassenBald);
  $("ansicht-maske").addEventListener("click", () => ansichtWaehlen("maske"));
  $("ansicht-ki").addEventListener("click", () => {
    if ($("ansicht-ki").getAttribute("aria-disabled") === "true") kiSperreZeigen();
    else ansichtWaehlen("ki");
  });
  window.addEventListener("popstate", verlaufGefolgt);
  kopfMessen();
  schieneEinrichten();

  document.addEventListener("click", (e) => {
    const menu = $("kontext");
    if (menu && !menu.hidden && !menu.contains(e.target)) {
      kontextSchliessen();
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") kontextSchliessen();
  });
  $("einst-suche").addEventListener("input", einstFiltern);
  // «Prompt & maskierter Text» klappt auf und zu;
  // zugeklappt gehoert die ganze Hoehe dem Promptfeld.
  // Untereinander ist Platz: dort steht sie offen, acht Zeilen hoch.
  z.hinausAuf = vorschauVorgabe();
  window.matchMedia("(max-width: 81.24em), (max-height: 44em)")
    .addEventListener("change", vorschauFolgt);
  window.matchMedia("(max-height: 30em)").addEventListener("change", vorschauFolgt);
  $("hinaus-klappe").addEventListener("click", () => {
    z.hinausAuf = !z.hinausAuf;
    zeichne();
  });
  for (const b of document.querySelectorAll(".gross-knopf")) {
    b.addEventListener("click", (e) => {
      e.stopPropagation();
      kachelGross(z.gross === b.dataset.kachel ? null : b.dataset.kachel);
    });
  }
  $("kachel-grund").addEventListener("click", () => kachelGross(null));
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || !z.gross || e.defaultPrevented) return;
    // Erst ein offenes Menue oder ein Dialog, dann die grosse Kachel.
    if (!$("kontext").hidden || !$("einst").hidden || !$("frage").hidden
        || !$("seite").hidden || z.vorlagenOffen) return;
    kachelGross(null);
  });
  $("hinweise-info").addEventListener("click", () => {
    z.hinweiseAuf = !z.hinweiseAuf;
    zeichneHinweise();
  });
  $("vok-suche").addEventListener("input", (e) => {
    z.vokSuche = e.target.value;
    zeichneVokabular();
  });
  // Bei offenem Tagmenue rollt NUR seine Liste, wo die Maus auch steht. Ohne das reichte der Browser das Rad ueber Kopf
  // und Suchzeile, und am Ende der Liste, an die Seite dahinter weiter.
  // `passive: false`, sonst gilt `preventDefault()` nicht.
  document.addEventListener("wheel", (e) => {
    const menu = $("kontext");
    if (!menu || menu.hidden || !menu.classList.contains("tagmenu")) return;
    e.preventDefault();
    const rollen = menu.querySelector(".tagrollen");
    if (!rollen) return;
    const zeile = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? rollen.clientHeight : 1;
    rollen.scrollTop += e.deltaY * zeile;
  }, { passive: false });
  // Das Gegenstueck fuer den Finger haengt NICHT dauernd an der Seite,
  // sondern nur bei offenem Tagmenue: `tagmenuWischAn()` oben in dieser Datei.
  // Das Vorlagenmenue haengt an einer festen Stelle: beim Rollen der Seite
  // (nicht seiner eigenen Liste) und bei Groessenaenderung geht es zu.
  //
  // ⚠️ Nur wenn das Rollen den KNOPF bewegt. In der
  // schmalen Ansicht rollt beim Neuzeichnen die Schrittleiste zum aktuellen
  // Schritt, und dieses Rollen schloss das Menue im selben Augenblick, in
  // dem es aufging: der Knopf tat scheinbar nichts.
  //
  // ⚠️ Seit dem Handytest vom 20.11.2026 folgt es dem Knopf, statt zuzugehen.
  // Auf dem Handy rollt die Seite und aendert sich die Fensterhoehe laufend:
  // die Adressleiste blendet sich beim Rollen aus, die Tastatur geht auf,
  // sobald man ins Suchfeld tippt. Jedes davon schloss das Menue. Zu geht es
  // erst, wenn der Knopf das Fenster verlaesst, oder bei neuer BREITE.
  const vorlagenFolgen = () => {
    if (!z.vorlagenOffen) return;
    const k = $("knopf-vorlagen").getBoundingClientRect();
    // Ein unsichtbarer Knopf (`display: none`) meldet ueberall 0; das Menue
    // rutschte dann nach links oben, statt zuzugehen.
    const weg = k.width === 0 && k.height === 0;
    if (weg || k.top + k.height < 0 || k.top > window.innerHeight) vorlagenAuf(false);
    else vorlagenMenuSetzen();
  };
  document.addEventListener("scroll", (e) => {
    if (z.vorlagenOffen && rolltUm(e.target, $("knopf-vorlagen"))) vorlagenFolgen();
  }, true);
  let vorlagenBreite = window.innerWidth;
  window.addEventListener("resize", () => {
    const breiter = window.innerWidth !== vorlagenBreite;
    vorlagenBreite = window.innerWidth;
    if (!z.vorlagenOffen) return;
    if (breiter) vorlagenAuf(false);
    else vorlagenFolgen();
  });
  // Der Tooltip haengt an einer festen Stelle; beim Rollen gehoert er weg.
  document.addEventListener("scroll", tippWeg, true);

  // --- Einstellungen ---
  $("knopf-einstellungen").addEventListener("click", einstellungenOeffnen);
  $("knopf-einst-zu").addEventListener("click", einstellungenSchliessen);
  $("knopf-einst-abbrechen").addEventListener("click", einstellungenAbbrechen);
  // Escape bricht ab — aber nicht, wenn die Rueckfrage darueber offen ist:
  // deren eigener Horcher nimmt das Escape (und ruft `preventDefault`).
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || e.defaultPrevented) return;
    if ($("einst").hidden || !$("frage").hidden) return;
    einstellungenAbbrechen();
  });
  $("frage-ja").addEventListener("click", () => frageSchliessen(true));
  $("frage-nein").addEventListener("click", () => frageSchliessen(false));
  // Ein Klick neben den Kasten ist ein Nein — nie ein Ja.
  hintergrundSchliesst($("frage"), () => frageSchliessen(false));
  $("frage").addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.preventDefault(); frageSchliessen(false); }
    else if (e.key === "Enter" && e.target === $("frage-eingabe")) {
      e.preventDefault(); frageSchliessen(true);
    }
  });
  $("knopf-seite-zu").addEventListener("click", seiteSchliessen);
  // Der Klick auf den Hintergrund schliesst ebenfalls. Nur der Hintergrund
  // selbst, nicht ein Kind — sonst schloesse jeder Klick im Text die Seite.
  hintergrundSchliesst($("seite"), seiteSchliessen);
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape" || e.defaultPrevented) return;
    if ($("seite").hidden || !$("frage").hidden) return;
    e.preventDefault();
    seiteSchliessen();
  });

  // Der Willkommensschirm: Kreuz, Escape und der Hintergrund schliessen,
  // die Pfeiltasten blaettern, das Kreuzchen merkt sich sofort.
  const willkommenZu = $("knopf-willkommen-zu");
  willkommenZu.append(zeichenSinnbild("schliessen", KNOPFBILDER));
  willkommenZu.addEventListener("click", () => willkommenSchliessen(false));
  hintergrundSchliesst($("willkommen"), () => willkommenSchliessen(false));
  $("knopf-willkommen-zurueck").addEventListener("click",
    () => willkommenBlaettern(-1));
  $("knopf-willkommen-weiter").addEventListener("click", () => {
    if (z.willkommenSeite >= willkommenNummern().length - 1) {
      willkommenSchliessen(false);
    } else {
      willkommenBlaettern(1);
    }
  });
  $("willkommen-nie").addEventListener("change",
    (e) => markeSetzen("willkommen", e.target.checked));
  const anleitungZu = $("knopf-anleitung-zu");
  anleitungZu.append(zeichenSinnbild("schliessen", KNOPFBILDER));
  anleitungZu.addEventListener("click", anleitungSchliessen);
  hintergrundSchliesst($("anleitung"), anleitungSchliessen);
  $("knopf-anleitung-zurueck").addEventListener("click",
    () => anleitungBlaettern(-1));
  $("knopf-anleitung-weiter").addEventListener("click", () => {
    if (z.anleitungSeite >= anlSeiten().length - 1) anleitungSchliessen();
    else anleitungBlaettern(1);
  });
  window.addEventListener("resize", () => {
    if (!$("anleitung").hidden) anleitungAusrichten();
  });
  $("anleitung-nie").addEventListener("change",
    (e) => markeSetzen("anleitung", e.target.checked));
  $("anleitung").addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.preventDefault(); anleitungSchliessen(); }
    else if (e.key === "ArrowRight") { e.preventDefault(); anleitungBlaettern(1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); anleitungBlaettern(-1); }
  });
  $("willkommen").addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.preventDefault(); willkommenSchliessen(false); }
    else if (e.key === "ArrowRight") { e.preventDefault(); willkommenBlaettern(1); }
    else if (e.key === "ArrowLeft") { e.preventDefault(); willkommenBlaettern(-1); }
  });
  // Seit 17.10.2026 ein ABBRECHEN, kein Speichern (Issue #11) — wie bei der
  // Rueckfrage: ein Klick neben den Kasten ist ein Nein, nie ein Ja.
  hintergrundSchliesst($("einst"), einstellungenAbbrechen);

  // Die Portpruefung fragt wirklich nach und liest `dienst`. Wer auf 4141
  // antwortet, ist noch lange nicht MASCHERA.
  for (const feld of ["einst-adresse", "einst-port"]) {
    $(feld).addEventListener("input", () => zeichnePruefknopf());
  }
  $("knopf-pruefen").addEventListener("click", async () => {
    const befund = $("einst-befund");
    // Neue Adresse: speichern und — im eigenen Fenster — neu starten. Im
    // Browser kann sich die Seite nicht selbst neu starten; dann sagt sie,
    // ab wann es gilt.
    if (adresseGeaendert()) {
      befundeLeeren();
      try {
        await sichereEinstellungen();
      } catch (e) {
        const wo = befundFuer(e);
        feldMarkieren(e, gesendeteDienste());
        wo.className = "einst-befund schlecht";
        wo.textContent = fehlerText(e);
        zeichneDienstliste();
        wo.scrollIntoView({ block: "center" });
        return;
      }
      // Jetzt gespeichert: ein spaeteres Abbrechen nimmt das nicht zurueck.
      z.einstVorher = einstMomentaufnahme();
      if (kannNeuStarten()) {
        befund.className = "einst-befund";
        befund.textContent = t().startetNeu;
        await window.pywebview.api.neustart();
      } else {
        befund.className = "einst-befund gut";
        befund.textContent = t().giltNachNeustart;
      }
      return;
    }
    const adr = $("einst-adresse").value.trim() || "127.0.0.1";
    // Kein Rueckfall auf eine Zahl. Ist das Feld leer, gibt es nichts zu
    // pruefen, und das gehoert gesagt statt geraten: eine Pruefung gegen einen
    // erratenen Port meldete etwas ueber einen anderen Dienst, als der Anwender
    // vor sich sieht.
    const port = $("einst-port").value.trim();
    if (!port) {
      befund.className = "einst-befund schlecht";
      befund.textContent = t().portFehlt;
      return;
    }
    befund.className = "einst-befund";
    befund.textContent = t().pruefeLaeuft;
    try {
      /* nach-aussen-erlaubt: Portpruefung
       * Die EINZIGE Stelle, die eine fremde Adresse anspricht — und sie muss es,
       * sonst prueft sie nichts. Was hinausgeht, ist ein GET auf `/api/zustand`
       * an eine Adresse, die der Anwender selbst getippt hat. Kein
       * Dokumentinhalt, kein Woerterbuch, kein Platzhalter. `tests/test_app.py`
       * zaehlt die so markierten Stellen und schlaegt an, sobald es mehr als diese
       * eine wird.
       */
      // IPv6 (`::1`) in Klammern, sonst ist die Adresse ungueltig.
      const wirt = adr.includes(":") && !adr.startsWith("[") ? "[" + adr + "]" : adr;
      const a = await fetch("http://" + wirt + ":" + port + "/api/zustand");
      const d = await a.json();
      if (d.dienst !== "maschera") {
        befund.className = "einst-befund schlecht";
        befund.textContent = t().falscherDienst.replace("{}", String(d.dienst));
        return;
      }
      befund.className = "einst-befund gut";
      befund.textContent = t().dienstDa
        .replace("{v}", d.version || "?")
        .replace("{m}", d.modell || "—");
    } catch (e) {
      befund.className = "einst-befund schlecht";
      // Kommt die Anfrage nicht an, ist das die ganze Auskunft: dort horcht
      // niemand. «Keine Antwort: Keine Verbindung …» sagte dasselbe zweimal.
      befund.textContent = e instanceof TypeError
        ? t().keinDienstDa.replace("{}", adr + ":" + port)
        : t().keinDienst.replace("{}", fehlerText(e));
    }
  });

  // Vorgabedienste zurueckholen (seit 2.1, Feedback 21.10.2026): wer sie
  // beim Aufraeumen entfernt und gespeichert hat, hatte keinen Weg zurueck.
  // Fehlende werden angefuegt, eigene Dienste bleiben, nichts wird ersetzt.
  // Gespeichert wird erst mit «Speichern & schliessen», wie bei allem hier.
  $("knopf-dienste-vorgabe").addEventListener("click", () => {
    const da = new Set(z.dienste.map((d) => d.id));
    for (const d of DIENSTE) if (!da.has(d.id)) z.dienste.push({ ...d });
    zeichneDienstliste(); zeichneDienstmenu(); zeichne();
  });
  $("knopf-dienst-neu").addEventListener("click", () => {
    z.dienste.push({ id: "eigen" + Date.now(), name: "", url: "" });
    zeichneDienstliste();
    zeichne();
  });

  $("schalter-fenster").addEventListener("click", () => {
    z.eigenesFenster = !z.eigenesFenster;
    $("schalter-fenster").setAttribute("aria-checked",
                                       String(z.eigenesFenster));
  });

  // Diese beiden werden SOFORT gesichert. `app/fenster.py` liest sie beim
  // Start, nicht ueber die Oberflaeche — was hier nur in `z` stuende, waere
  // beim naechsten Oeffnen wieder fort.
  $("schalter-tray").addEventListener("click", () => {
    z.tray = !z.tray;
    $("schalter-tray").setAttribute("aria-checked", String(z.tray));
    merkeFenster();
  });
  // Sofort beim Dienst, nicht erst beim Speichern: der Schluessel entsteht
  // dort, und er soll sofort zum Kopieren dastehen.
  $("schalter-schnittstelle").addEventListener("click", () => {
    schnittstelleSetzen(!z.schnittstelleAn);
  });
  $("knopf-schluessel-neu").addEventListener("click", () => {
    schnittstelleSetzen(true);
  });
  $("knopf-schluessel-kopieren").addEventListener("click", schluesselKopieren);
  $("schalter-widget").addEventListener("click", () => {
    z.fenstermodus = z.fenstermodus === "widget" ? "voll" : "widget";
    $("schalter-widget").setAttribute("aria-checked",
                                      String(z.fenstermodus === "widget"));
    merkeFenster();
  });

  // Der Schalter speichert sofort, samt dem Text im Feld: «aus» soll nicht
  // erst mit einem zweiten Knopf gelten (seit 2.10.0).
  $("schalter-regeln").addEventListener("click", async () => {
    const befund = $("einst-regeln-befund");
    const neu = !z.regelnAn;
    try {
      const d = await setzeRegeln($("einst-regeln").value, neu);
      regelnSchalterZeigen(neu);
      befund.className = "einst-befund gut";
      befund.textContent = warnungText(d);
    } catch (e) {
      befund.className = "einst-befund schlecht";
      befund.textContent = fehlerText(e);
    }
  });
  $("knopf-regeln-speichern").addEventListener("click", async () => {
    const befund = $("einst-regeln-befund");
    try {
      const d = await setzeRegeln($("einst-regeln").value, true);
      befund.className = "einst-befund gut";
      befund.textContent = warnungText(d);
    } catch (e) {
      // ⚠️ Abgelehnte Regeln lassen die bestehende Datei unberuehrt — das
      // macht der Server. Hier zaehlt nur, dass der Grund sichtbar wird.
      befund.className = "einst-befund schlecht";
      befund.textContent = fehlerText(e);
    }
  });

  // Bereich 02 von Hand korrigieren: falsch markierte Bereiche oder
  // einzelne Woerter lassen sich im Text selbst berichtigen.
  //
  // Warum das traegt: `POST /api/zurueckwandeln` arbeitet ueber die
  // PLATZHALTER im Text und nicht ueber Textstellen. Ein frei bearbeiteter
  // Text laesst sich deshalb genauso zurueckwandeln — solange die Platzhalter
  // stehen bleiben. Und `zeichneMaskiert()` baut die Plaketten aus dem TEXT
  // (ueber `PH_RE`); die Spannen liefern nur Quelle und Vertrauen und werden
  // ueber den Platzhaltertext zugeordnet.
  $("knopf-bearbeiten").addEventListener("click", () => {
    z.bearbeiten = !z.bearbeiten;
    if (z.bearbeiten) {
      $("maskiert-feld").value = (z.antwort && z.antwort.maskiert) || "";
    } else {
      pruefePlatzhalter();
      zeichneMaskiert();
    }
    zeichne();
    if (z.bearbeiten) $("maskiert-feld").focus();
  });

  $("maskiert-feld").addEventListener("input", (e) => {
    if (!z.antwort) return;
    z.antwort.maskiert = e.target.value;
    // Der Zaehler im Kopf und der Kasten «Das geht hinaus» haengen daran.
    // Ohne dieses `zeichne()` zeigte die Oberflaeche waehrend des Tippens eine
    // Zeichenzahl, die nicht mehr stimmt — und mit dieser Zahl entscheidet der
    // Anwender, was er hinausgibt.
    zeichne();
  });

  // Der maskierte Text wandert in den Anhang, und es geht weiter zu 03.
  // Zwei Knoepfe, ein Weg: untereinander steht derselbe Knopf auch unter dem
  // Vokabular, wer dort korrigiert, geht von dort weiter.
  const uebernehmen = () => {
    // ⚠️ HIER wandert der maskierte Text hinueber, nirgends sonst.
    z.uebernommen = true;
    // Der Balken zeigt, dass im Kasten etwas dazugekommen ist: erst dreht
    // es, dann bleibt ein Haken stehen, solange uebernommen ist.
    z.uebernahmeLaeuft = true;
    setTimeout(() => { z.uebernahmeLaeuft = false; zeichne(); }, UEBERNAHME_DAUER);
    // Der Haken allein war zu klein, um ihn zu bemerken: der ganze Balken leuchtet zweimal auf. Aufgeklappt wird
    // er nicht, sonst laege die Tafel ueber dem Promptfeld, in dem der
    // Fokus gleich steht.
    const klappe = $("hinaus-klappe");
    klappe.classList.remove("blitz");
    void klappe.offsetWidth;
    klappe.classList.add("blitz");
    setTimeout(() => klappe.classList.remove("blitz"), BLITZ_DAUER);
    zeichne();
    handlungSprung("b03");
    // Ohne Rollen: ein `focus()` rollte selbst und warf den Sprung zu 03
    // wieder 415 px zurueck (gemessen 20.11.2026, 375 px breit).
    fokusOhneSprung($("prompt"));
  };
  $("knopf-uebernahme").addEventListener("click", uebernehmen);
  $("reiter-text").addEventListener("click", () => reiterWaehlen("text"));
  $("reiter-vok").addEventListener("click", () => reiterWaehlen("vok"));
  reiterZeigen();
  window.addEventListener("resize", reiterZeigen);

  $("antwort04").addEventListener("input", (e) => {
    z.antwort04 = e.target.value;
    zeichne();
  });
  // Auch bei Ctrl+V, nicht nur ueber den Knopf: ein Weg, der repariert, und
  // einer, der es nicht tut, waeren zwei Verhaltensweisen fuer denselben
  // Handgriff.
  //
  // `setTimeout(…, 0)`: im `paste`-Ereignis steht der neue Text noch nicht im
  // Feld. Es abzufangen und selbst einzusetzen waere kuerzer und schlechter —
  // dann ginge das Rueckgaengigmachen des Browsers verloren.
  $("antwort04").addEventListener("paste", () => {
    setTimeout(() => antwortUebernehmen($("antwort04").value), 0);
  });
  $("knopf-leeren-antwort").addEventListener("click", () => {
    z.antwort04 = ""; $("antwort04").value = ""; zeichne();
  });
  // Der Papierkorb in 05 leert NUR Bereich 05. Das Woerterbuch bleibt, und
  // der Text in 04 bleibt: wer mit dem Ergebnis unzufrieden ist, will es neu
  // einpflegen, nicht von vorne anfangen. Dafuer gibt es «Neu», und der fragt
  // vorher.
  $("knopf-leeren-final").addEventListener("click", () => {
    z.final = null;
    z.finalBearbeitet = null;
    $("final").value = "";
    zeichne();
  });
  // Der einzige Weg zurueck seit 2.1: die Antwort in 04 einpflegen.
  $("knopf-einpflegen04").addEventListener("click", () => {
    einpflegen(z.antwort04);
  });

  // Bereich 05 ist bearbeitbar. Der Zeichenzaehler muss mitgehen, sonst
  // zeigt er die Fassung des Servers zu einem Text, den der Anwender laengst
  // geaendert hat.
  $("final").addEventListener("input", () => {
    z.finalBearbeitet = $("final").value;
    $("zahl-05").textContent = t().zeichenN($("final").value.length);
  });

  $("prompt").addEventListener("input", (e) => {
    z.prompt = e.target.value;
    zeichne();
  });

  async function inZwischenablage(text, spanne) {
    try {
      await navigator.clipboard.writeText(text);
      const alt = $(spanne).textContent;
      $(spanne).textContent = t().kopiert;
      // Zurueck auf das, was vorher dastand: nicht jeder Kopierknopf heisst
      // «Kopieren» (in 03 «Prompt kopieren»).
      setTimeout(() => { $(spanne).textContent = alt; }, 1400);
      return true;
    } catch (e) { return false; }
  }

  $("knopf-kopieren-prompt").addEventListener("click", () => {
    if (z.prompt.trim()) inZwischenablage(z.prompt, "kopieren-prompt-text");
  });
  // Kein eigener Kopierknopf fuer «Das geht hinaus» mehr (seit 2.1): der
  // Sendeknopf kopiert genau diesen Text.

  /* Das Dienstmenue unter den Knopf stellen.
   * NACH UNTEN, weil der Pfeil nach unten zeigt. Nach oben weicht es nur aus,
   * wenn unten wirklich kein Platz ist; ein Menue, das halb unter dem
   * Fensterrand steht, waere schlechter als eines, das die Richtung wechselt.
   * Rechtsbuendig zum Knopf.
   */
  function dienstmenuStellen() {
    const knopf = $("knopf-dienstmenu");
    menuStellen($("dienstmenu"), knopf.closest(".sendegruppe") || knopf);
  }
  // Dasselbe fuer jedes Menue an einem Splitknopf (seit 3.0.0 auch
  // das Dokumentmenue in 02).
  function menuStellen(menu, gruppe) {
    const k = gruppe.getBoundingClientRect();
    const luft = 4;
    // Erst messen, dann stellen: vorher steht die Breite noch nicht fest.
    menu.style.left = "0px";
    menu.style.top = "0px";
    const m = menu.getBoundingClientRect();
    const unten = k.bottom + luft;
    const passt = unten + m.height <= window.innerHeight - luft;
    menu.style.top = (passt ? unten : Math.max(luft, k.top - luft - m.height))
                     + "px";
    menu.style.left = Math.max(luft,
      Math.min(k.right - m.width, window.innerWidth - luft - m.width)) + "px";
  }

  $("knopf-dienstmenu").addEventListener("click", (e) => {
    e.stopPropagation();
    const menu = $("dienstmenu");
    menu.hidden = !menu.hidden;
    if (!menu.hidden) dienstmenuStellen();
    $("knopf-dienstmenu").setAttribute("aria-expanded", String(!menu.hidden));
  });
  // ⚠️ Ein `fixed` Menue haengt nicht mehr am Knopf. Rollt die Spalte oder
  // aendert sich das Fenster, stuende es sonst irgendwo im Raum. Beide
  // Ereignisse in der Erfassungsphase, damit auch das Rollen INNERHALB
  // eines Kastens ankommt — es steigt nicht auf.
  const menueNachfuehren = () => {
    if (!$("dienstmenu").hidden) dienstmenuStellen();
    if (!$("dokumentmenu").hidden) menuStellen($("dokumentmenu"), $("dokgruppe"));
  };
  window.addEventListener("resize", menueNachfuehren);
  window.addEventListener("scroll", menueNachfuehren, true);
  document.addEventListener("click", () => {
    const menu = $("dienstmenu");
    if (menu && !menu.hidden) {
      menu.hidden = true;
      $("knopf-dienstmenu").setAttribute("aria-expanded", "false");
    }
    if (!$("dokumentmenu").hidden) {
      $("dokumentmenu").hidden = true;
      $("knopf-dokumentmenu").setAttribute("aria-expanded", "false");
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !$("dokumentmenu").hidden) {
      $("dokumentmenu").hidden = true;
      $("knopf-dokumentmenu").setAttribute("aria-expanded", "false");
    }
  });

  // Das Burgermenue — dasselbe Muster wie das Dienstmenue darueber.
  $("knopf-burger").addEventListener("click", (e) => {
    e.stopPropagation();
    burgerAuf(!z.burgerOffen);
  });
  $("burgermenu").addEventListener("click", (e) => e.stopPropagation());
  document.addEventListener("click", () => {
    if (z.burgerOffen) burgerAuf(false);
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && z.burgerOffen) burgerAuf(false);
  });
  // Tab auf dem Arbeitsweg, Pfeile durch die Nebenknoepfe (siehe ARBEITSWEG).
  document.addEventListener("keydown", tabWeg);
  document.addEventListener("mousedown", () => {
    document.documentElement.removeAttribute("data-tastatur");
  });
  document.addEventListener("keydown", pfeilWeg);
  // Die Ablage ist ein <label> um ein verstecktes Dateifeld und war darum
  // mit der Tastatur nicht erreichbar. Jetzt in der Pfeilgruppe von 01.
  $("ablage").addEventListener("keydown", (e) => {
    if (e.key !== "Enter" && e.key !== " ") return;
    e.preventDefault();
    $("datei").click();
  });

  // **Es wird nichts gesendet.** `/api/senden` gibt es nicht und wird es
  // nicht geben. Was hier passiert, ist genau zweierlei: Text in die
  // Zwischenablage, Dienst im Browser oeffnen. Der Anwender fuegt selbst ein.
  // Damit sieht er, was hinausgeht, und keine Zeile verlaesst das Geraet ohne
  // seinen Griff zur Tastatur.
  $("knopf-senden").addEventListener("click", async () => {
    const text = ausgehend();
    if (!text.trim()) return;
    const d = dienstJetzt();
    // ⚠️ UNTER macOS UND WINDOWS IM EIGENEN FENSTER GENAU WIE IM BURGERMENUE:
    // ein echter Verweis, den die Anwendung selbst im Standardbrowser oeffnet.
    // Die Menue-Links gingen dort von Anfang an; `window.open` nach dem `await`
    // des Kopierens tat nichts, weil die Nutzergeste dann verbraucht ist
    // (WKWebView). Deshalb: das Kopieren STARTEN (ohne zu warten), den Verweis
    // SOFORT anklicken — beides noch in der Geste —, und erst danach warten.
    // Das Kopieren beginnt vor dem Oeffnen, damit das Fenster beim Schreiben
    // noch den Fokus hat.
    const ueberVerweis = dienstUeberVerweis();
    let kopiert = Promise.resolve();
    try {
      kopiert = Promise.resolve(navigator.clipboard.writeText(text))
        .catch(() => {});
    } catch (e) { /* keine Zwischenablage: weiter, der Dienst oeffnet trotzdem */ }
    if (ueberVerweis) dienstOeffnenAlsVerweis(d.url);
    await kopiert;
    // Nicht `inZwischenablage` — die setzt nach 1400 ms auf «Kopieren» zurueck,
    // waehrend dieser Ablauf die volle Beschriftung wiederherstellt. Beide
    // zusammen ergaeben ein Flackern zwischen drei Texten.
    $("senden-text").textContent = t().kopiertK;
    clearTimeout(z.sendeUhr);
    z.sendeUhr = setTimeout(() => {
      z.sendeUhr = null;
      sendeBeschriftung();
    }, 3000);
    // Unter Linux (Qt) und im Browser geht `window.open`: Text zuerst, dann der
    // Dienst. EIN Aufruf, kein Rueckfall. `noopener` im Merkmalsstring laesst
    // `window.open` laut Spezifikation `null` zurueckgeben — auch wenn das
    // Fenster aufgeht. Ein `if (!fenster)`-Rueckfall hielte das fuer ein
    // Scheitern und oeffnete ein zweites Mal.
    //
    // Eigenes Fenster statt Reiter: MASCHERA bleibt sichtbar und wird nicht
    // mitgeschlossen, wenn jemand nur den Reiter schliessen wollte — und beim
    // Schliessen ist das Woerterbuch weg. Die GROESSENANGABEN machen aus dem
    // Reiter ein Fenster, nicht der Fenstername; `noopener` verhindert, dass
    // die geoeffnete Seite auf dieses Fenster zugreift.
    if (!ueberVerweis) {
      window.open(d.url, "_blank", z.eigenesFenster
        ? "noopener,noreferrer,width=1100,height=900"
        : "noopener,noreferrer");
    }
    // Untereinander steht 04 als Naechstes: dort wird die Antwort
    // eingefuegt, wenn der Anwender aus dem Dienst zurueckkommt.
    handlungSprung("b04");
  });

  // ⚠️ Steht der Schalter auf aus, entsteht gar kein Woerterbuch — die
  // Anfrage traegt `"woerterbuch": false`. Dann ist die Maskierung
  // endgueltig, weil die Daten, aus denen sich die Zuordnung
  // rekonstruieren liesse, erst gar nicht entstehen. Das ist ein anderer
  // Ablauf, kein Verschweigen.
  // ⚠️ SOFORT ANWENDEN, nicht erst beim Speichern. Eine Farbwahl, die man
  // erst nach dem Schliessen des Dialogs sieht, kann man nicht beurteilen —
  // man muesste dreimal auf und zu, um zwei Stufen zu vergleichen.
  // ⚠️ EIN Horcher auf der Reihe statt drei auf den Knoepfen. Der
  // naechste Eintrag braucht dann keinen eigenen — dieselbe Ueberlegung
  // wie beim Rechtsklickmenue, das an der Eigenschaft haengt und nicht an
  // einer Liste von Kennungen.
  $("einst-thema").addEventListener("click", (e) => {
    const k = e.target.closest && e.target.closest("[data-thema]");
    if (!k) return;
    z.thema = THEMEN.includes(k.dataset.thema) ? k.dataset.thema
                                               : "automatisch";
    themaAnwenden();
  });
  $("einst-schriftart").addEventListener("change", (e) => {
    z.schriftart = SCHRIFTEN[e.target.value] ? e.target.value : "werk";
    schriftAnwenden();
  });
  $("einst-schriftgroesse").addEventListener("change", (e) => {
    const n = parseInt(e.target.value, 10);
    z.schriftgroesse = GROESSEN.includes(n) ? n : 100;
    schriftAnwenden();
  });
  $("knopf-leeren-orig").addEventListener("click", () => {
    z.orig = "";
    $("orig").value = "";
    zeichne();
  });
  $("knopf-leeren-prompt").addEventListener("click", () => {
    z.prompt = "";
    $("prompt").value = "";
    zeichne();
  });
  $("knopf-einfuegen-antwort").addEventListener("click", antwortEinfuegen);
  $("knopf-datei-antwort").addEventListener("click", () => $("datei-antwort").click());
  $("datei-antwort").addEventListener("change", (e) => {
    dateiZurueck([...(e.target.files || [])]);
    e.target.value = "";
  });
  $("knopf-herunter-mask").addEventListener("click", () => {
    textHerunter(z.antwort && z.antwort.maskiert, "maschera-maskiert");
  });
  $("knopf-herunter-dokument").addEventListener("click", dokumentHerunter);
  // Die zwei Knoepfe neben dem Splitknopf (breit): je ein Weg, gemerkt wie
  // im Menue, damit schmal danach derselbe links im Splitknopf steht.
  for (const [id, mitTags] of [["knopf-dok-tags", true], ["knopf-dok-schwarz", false]]) {
    $(id).addEventListener("click", () => {
      tagsMerken(mitTags);
      zeichne();
      dokumentHerunter();
    });
  }
  $("knopf-dokumentmenu").addEventListener("click", (e) => {
    e.stopPropagation();
    const menu = $("dokumentmenu");
    menu.hidden = !menu.hidden;
    if (!menu.hidden) menuStellen(menu, $("dokgruppe"));
    $("knopf-dokumentmenu").setAttribute("aria-expanded", String(!menu.hidden));
  });
  $("knopf-warten-ab").addEventListener("click", warteAbbrechen);
  $("knopf-herunter-final").addEventListener("click", () => {
    // Der FELDINHALT, nicht `z.final.text` — Bereich 05 ist ein Textfeld, und
    // der Anwender kann ihn geaendert haben.
    textHerunter(finalText(), "maschera-final");
  });
  $("knopf-final-kopieren").addEventListener("click", () => {
    if (finalText()) {
      inZwischenablage(finalText(), "final-kopieren-text");
    }
  });
  $("knopf-vorlagen").addEventListener("click", (e) => {
    e.stopPropagation();
    vorlagenAuf(!z.vorlagenOffen);
  });
  $("vorlagen-filter").addEventListener("input", (e) => {
    z.vorlagenFilter = e.target.value;
    zeichne();
    $("vorlagen-filter").focus();
  });
  $("vorlagen-filter").addEventListener("keydown", (e) => {
    if (e.key === "Escape") { vorlagenAuf(false); return; }
    if (e.key !== "Enter") return;
    const suche = z.vorlagenFilter.trim().toLowerCase();
    const erste = z.vorlagen.find(
      (v) => !suche || v.name.toLowerCase().includes(suche));
    if (erste) vorlageNehmen(erste);
  });
  $("vorlagen-menu").addEventListener("click", (e) => e.stopPropagation());
  // Klick daneben schliesst — sonst verdeckt das Menue das Promptfeld, in
  // das man gerade tippen will.
  document.addEventListener("click", () => {
    if (z.vorlagenOffen) vorlagenAuf(false);
  });
  $("knopf-vorlage-sichern").addEventListener("click", vorlageSpeichern);

  $("knopf-vok-herunter").addEventListener("click",
                                           vokabularSichern);
  $("knopf-vok-hoch").addEventListener("click", () => {
    $("vok-datei").click();
  });
  $("vok-datei").addEventListener("change", (e) => {
    const datei = e.target.files && e.target.files[0];
    // ⚠️ Das Feld leeren, sonst loest dieselbe Datei beim zweiten Mal kein
    // `change` aus — der Knopf sähe kaputt aus, obwohl er tut, was er soll.
    e.target.value = "";
    z.vokMeldung = null;
    if (datei) vokabularEinlesen(datei);
  });


  // Nichts wird auf die Festplatte geschrieben. Damit ist das Woerterbuch
  // nach dem Schliessen unwiederbringlich weg, und ein maskierter Text ohne
  // Woerterbuch laesst sich NIE mehr zurueckwandeln. Man haette dann eine
  // Antwort voller [FULLNAME_1] und keine Moeglichkeit, sie aufzuloesen.
  // Vor- und Zurueckwaerts im Browser holt die Seite aus dem Zwischenspeicher;
  // dann laeuft `start` nicht noch einmal.
  window.addEventListener("pageshow", () => {
    if (abgleichOrig()) zeichne();
  });

  // ⚠️ Die Rueckfrage des Browsers beim Neuladen laesst sich nicht
  // gestalten — Titel, Sprache und Knoepfe setzt Edge («Leave site?»).
  // Im eigenen Fenster laedt nur die Tastatur neu; dort fragt der eigene
  // Dialog, und die Browserfrage bleibt das Netz fuer den Browserbetrieb.
  document.addEventListener("keydown", async (e) => {
    const neuladen = e.key === "F5"
      || ((e.ctrlKey || e.metaKey) && (e.key === "r" || e.key === "R"));
    if (!neuladen || !hatWoerterbuch()) return;
    e.preventDefault();
    const n = Object.keys(z.antwort.woerterbuch).length;
    if (!(await frage(t().neuladenFrage.replace("{}", String(n))))) return;
    neuladenErlauben();
    window.location.reload();
  });

  // Wer die Seite waehrend der Arbeit verlaesst, laesst auf dem Server nichts
  // weiterrechnen.
  window.addEventListener("pagehide", () => { if (z.laeuft) laufBeenden(z.laufKennung); });
  window.addEventListener("beforeunload", (e) => {
    if (neuladenErlaubt || !hatWoerterbuch()) return;
    e.preventDefault();
    e.returnValue = "";
  });
}

/* Den Zustand aus dem Feld nachziehen. Gibt zurueck, ob sich etwas
 * geaendert hat — damit nicht bei jedem Aufruf neu gezeichnet wird. */
function abgleichOrig() {
  const wert = $("orig").value || "";
  if (wert === z.orig) return false;
  z.orig = wert;
  return true;
}

/* Eine HANDLUNG springt in eine Kachel: dann gilt wieder der Ablauf, nicht
 * der zuletzt angetippte Schritt. Sonst blieb der Ring an 02 haengen, wer
 * vorher «Prüfen» angetippt hatte. Das Antippen in
 * der Schrittleiste springt weiter ueber `springeZu()` und behaelt seine
 * Mitte.
 */
function handlungSprung(kennung, unten = false) {
  z.schrittMitte = null;
  schrittMitteMarkieren();
  springeZu(kennung, unten);
}

/* Die Zeile zwischen 04 und 05 (nur untereinander sichtbar): waehrend des
 * Einpflegens mit Ladezeichen, danach bleibt sie mit gruenem Haken stehen,
 * solange 05 ein Ergebnis traegt. Mit «Neu»,
 * «Beispiel», einem neuen Lauf oder geleertem 05 geht sie.
 */
function zeichneEinpflegenZeile() {
  const zeile = $("einpflegen-zeile");
  const text = $("einpflegen-zeile-text");
  if (!zeile || !text) return;
  const laeuft = !!z.einpflegenLaeuft;
  const fertig = !laeuft && !!z.final;
  zeile.classList.toggle("an", laeuft || fertig);
  zeile.classList.toggle("fertig", fertig);
  text.textContent = laeuft ? t().einpflegenZeile
    : fertig ? t().eingepflegtZeile : "";
}

/* Eine Kachel vergroessern (seit 2.1, Feedback 21.10.2026): sie legt sich
 * als schwebende Tafel ueber die ganze Seite, um darin besser zu arbeiten.
 * Es bleibt DIESELBE Kachel, nur anders gesetzt (Klasse `.gross`): Text,
 * Einfuegemarke, Rollstand und Horcher bleiben erhalten. Zurueck ueber den
 * Knopf, Escape oder einen Klick auf den Grund.
 */
const GROSS_AUF = ["M15 3h6v6", "M9 21H3v-6", "m21 3-7 7", "m3 21 7-7"];
const GROSS_ZU = ["M4 14h6v6", "M20 10h-6V4", "m14 10 7-7", "m3 21 7-7"];
/* Die Bewegung ist die der Webseite beim Bildschirmfoto: 320 ms, schnell los und stark abbremsend
 * (`cubic-bezier(.2,.7,.2,1)`, wie `site/zoom.js`). Lage vorher und
 * nachher messen und den Rahmen der festen Tafel vom alten Rechteck ins neue
 * laufen lassen. Beim Schliessen umgekehrt, und erst am Ende kehrt sie ins
 * Raster zurueck.
 */
const GROSS_DAUER = 320, GROSS_KURVE = "cubic-bezier(.2,.7,.2,1)";
const UEBERNAHME_DAUER = 650;
const ANLEITUNG_VERZUG = 1000;  // ms nach dem ersten Maskieren
const BLITZ_DAUER = 1600;       // ms, zweimal Aufleuchten des Balkens in 03   // ms, wie die Vokabular-Phase beim Einpflegen
let grossVon = null;
let grossPlatz = null;
function grossBewegung(kachel, von, nach, zurueck) {
  if (typeof kachel.animate !== "function" || !von || !nach) return null;
  // Nur der RAHMEN bewegt sich: Lage, Breite und Hoehe der festen Tafel.
  // Mit `transform: scale` schrumpften Kopf, Knoepfe und Schrift mit, und
  // das ruckelte. So ordnet sich der Inhalt in jedem
  // Bild neu an und behaelt seine Groesse.
  const rahmen = (r) => ({
    left: r.left + "px", top: r.top + "px",
    width: r.width + "px", height: r.height + "px",
    right: "auto", bottom: "auto",
    // Die gemessenen Rechtecke tragen eine Verschiebung aus dem CSS schon
    // in sich (das grosse Vokabular steht mit `translateX(-50%)` mittig).
    // Liefe sie in der Bewegung mit, stuende die Tafel um eine halbe Breite
    // daneben, bis zum letzten Bild.
    transform: "none",
  });
  return kachel.animate(
    zurueck ? [rahmen(nach), rahmen(von)] : [rahmen(von), rahmen(nach)],
    { duration: GROSS_DAUER, easing: GROSS_KURVE, fill: zurueck ? "forwards" : "none" });
}
function kachelGross(kennung) {
  const vorher = z.gross;
  const neu = kennung || null;
  if (vorher === neu) return;
  const grund = $("kachel-grund");
  const fertigSetzen = () => {
    z.gross = neu;
    for (const k of document.querySelectorAll(".bereich.gross")) k.classList.remove("gross");
    if (z.gross && $(z.gross)) $(z.gross).classList.add("gross");
    grund.classList.toggle("an", !!z.gross);
    grossKnoepfeZeichnen();
    fussEinpassenBald();
  };
  // Zuerst eine offene schliessen, mit Bewegung zurueck an ihren Platz.
  if (vorher && $(vorher)) {
    const kachel = $(vorher);
    // `von` ist das Ziel der Bewegung (der Platz im Raster), `nach` die Lage,
    // in der die Kachel gerade steht: die Verschiebung rechnet vom
    // jetzigen Rechteck aus. Vertauscht wuchs die Kachel beim Schliessen
    // noch weiter.
    const a = grossBewegung(kachel, grossVon, kachel.getBoundingClientRect(), true);
    if (typeof grund.animate === "function" && !neu) {
      grund.animate([{ opacity: 1 }, { opacity: 0 }],
                    { duration: GROSS_DAUER, easing: "ease-in", fill: "forwards" });
    }
    let erledigt = false;
    const weiter = () => {
      if (erledigt) return;
      erledigt = true;
      if (a) a.cancel();
      z.gross = null;
      kachel.classList.remove("gross");
      if (grossPlatz) { grossPlatz.remove(); grossPlatz = null; }
      grund.classList.remove("an");
      grund.getAnimations && grund.getAnimations().forEach((x) => x.cancel());
      if (neu) kachelGross(neu); else fertigSetzen();
    };
    if (a) {
      a.onfinish = weiter;
      // Absicherung wie bei `springeZu`: liefert die Ansicht keine Bilder,
      // laeuft keine Animation zu Ende. Dann eben ohne Bewegung zurueck.
      setTimeout(weiter, GROSS_DAUER + 120);
    } else {
      weiter();
    }
    return;
  }
  // Oeffnen: Lage im Raster merken, gross setzen, vom alten Rechteck her.
  const kachel = $(neu);
  if (!kachel) return;
  grossVon = kachel.getBoundingClientRect();
  // Ein Platzhalter haelt ihren Platz im Raster frei:
  // ohne ihn rueckte die Nachbarkachel derselben Spalte nach oben, lag
  // hinter der Tafel, und beim Zurueckgehen fehlte sie.
  const stil = getComputedStyle(kachel);
  grossPlatz = el("div", "kachel-platz");
  grossPlatz.style.height = grossVon.height + "px";
  grossPlatz.style.flex = stil.flex;
  grossPlatz.style.order = stil.order;
  grossPlatz.style.margin = stil.margin;
  kachel.parentNode.insertBefore(grossPlatz, kachel);
  fertigSetzen();
  const auf = grossBewegung(kachel, grossVon, kachel.getBoundingClientRect(), false);
  if (auf) setTimeout(() => auf.cancel(), GROSS_DAUER + 120);
  if (typeof grund.animate === "function") {
    grund.animate([{ opacity: 0 }, { opacity: 1 }], { duration: GROSS_DAUER, easing: "ease-out" });
  }
}
function grossKnoepfeZeichnen() {
  const s = t();
  for (const b of document.querySelectorAll(".gross-knopf")) {
    const an = z.gross === b.dataset.kachel;
    b.setAttribute("aria-pressed", String(an));
    b.title = an ? s.verkleinern : s.vergroessern;
    b.setAttribute("aria-label", b.title);
    const bild = zeichenSinnbild("x", { x: an ? GROSS_ZU : GROSS_AUF });
    bild.setAttribute("width", "15");
    bild.setAttribute("height", "15");
    b.replaceChildren(bild);
  }
}

/* Eine Kachel kurz mit dem Ring zeigen. */
function blitzen(kennung, ms) {
  const k = $(kennung);
  if (!k) return;
  k.classList.add("blitz");
  setTimeout(() => k.classList.remove("blitz"), ms);
}

/* Die Aufloesung der Antwort aus Bereich 04.
 *
 * Seit 2.1 sieht man, was geschieht: eine Sekunde
 * lang leuchtet zuerst das Vokabular, das angewendet wird, daneben «wird
 * angewendet» mit Ladezeichen; danach leuchtet 05, wo das Ergebnis steht.
 * Das Ergebnis selbst wartet nicht auf die Bewegung — nur Ring, Wort und
 * Sprung folgen dem Takt.
 */
/* Takt:
 * Ring am Vokabular bis 450 ms, dann 0.2 s Ausblenden (`transition` an
 * `.bereich::after`), erst danach der Ring an 05. Waehrenddessen haelt
 * `z.einpflegenLaeuft` den Dauerring `.amzug` von 05 zurueck — er kaeme
 * sonst mit dem Ergebnis sofort, gleichzeitig mit dem Vokabular.
 */
const EINPFLEGEN_VOK = 450;
const EINPFLEGEN_05 = 650;
async function einpflegen(text) {
  if (!text || !text.trim()) return;
  const w = (z.antwort && z.antwort.woerterbuch) || {};
  const beginn = Date.now();
  const wort = $("vok-anwenden");
  $("vok-anwenden-text").textContent = t().anwenden;
  wort.classList.add("an");
  // Untereinander steht das Vokabular weit oben. Damit man den Schritt
  // trotzdem sieht, leuchtet zwischen 04 und 05 eine eigene Zeile auf. Nebeneinander blendet das CSS sie aus.
  z.einpflegenLaeuft = true;
  z.schrittMitte = null;
  zeichneEinpflegenZeile();
  schrittMitteMarkieren();
  // Gleich ans Ende: dort sieht man
  // die Zeile mit dem Ladezeichen, 05 sich fuellen und danach «eingepflegt».
  springeZu("version");
  blitzen("bvok", EINPFLEGEN_VOK);
  try {
    z.final = await zurueckwandeln(text, w);
    zeichne();
    setTimeout(() => {
      wort.classList.remove("an");
      z.einpflegenLaeuft = false;
      zeichneEinpflegenZeile();
      // Das Ende des Weges. Untereinander GANZ nach unten, nicht nur an den
      // Anfang von 05: sonst blieben Knoepfe, «+ Neu» und Fusszeile unter
      // dem Rand.
      // Ziel ist die Fassungsnummer in der Fusszeile; der Rollstand wird am
      // Seitenende von selbst begrenzt. Nebeneinander tut `springeZu` nichts.
      springeZu("version");
      schrittMitteMarkieren();
    }, Math.max(0, EINPFLEGEN_05 - (Date.now() - beginn)));
  } catch (e) {
    wort.classList.remove("an");
    z.einpflegenLaeuft = false;
    zeichneEinpflegenZeile();
    schrittMitteMarkieren();
    $("fehler").replaceChildren(
      meldungsZeile("fehler-text", () => fehlerText(e)));
  }
}

function hatWoerterbuch() {
  return !!(z.antwort && z.antwort.woerterbuch &&
            Object.keys(z.antwort.woerterbuch).length);
}

/* Dasselbe vor «Neu», «Beispiel» und einer neuen Datei: das Woerterbuch per
 * Knopf wegzuwerfen ist genauso endgueltig wie per Schliessen. */
/* «Neu» leert das GANZE Formular, nicht nur Spalte 1. Wer ein zweites
 * Dokument beginnt, arbeitete sonst mit dem Prompt und der Antwort des
 * vorigen weiter — bei einem Werkzeug, dessen Zweck das Trennen von
 * Dokumenten ist, die falsche Vorgabe.
 *
 * Gespeicherte Vorlagen bleiben. Geleert wird das FELD, nicht der Vorrat.
 */
function allesLeeren() {
  z.orig = "";
  z.datei = null;
  z.dateien = [];
  z.dateiText = "";
  z.antwort = null;
  z.bearbeiten = false;
  z.uebernommen = false;
  z.vokMeldung = null;
  z.prompt = "";
  z.vorlage = null;
  z.antwort04 = "";
  z.final = null;
  // Auch die Anzeige zurueck: aufgeklappte Tafeln zeigten sonst nur noch
  // den Platzhaltersatz.
  z.hinausAuf = vorschauVorgabe();
  z.hinweiseAuf = false;
  z.uebernahmeLaeuft = false;
  // Seit 2.2 auch das Uebrige, was eine Sitzung hinterlaesst (Musterfrage
  // zu 12.49): offene Rubriken im Rechtsklickmenue, Suchwoerter und Filter,
  // die vergroesserte Kachel. Nach «Neu» sieht MASCHERA aus wie beim Start.
  z.kontextOffen = new Set(["zuletzt", "haeufig"]);
  z.kontextSuche = "";
  z.vokSuche = "";
  z.vokFilter = "alle";
  z.vorlagenFilter = "";
  for (const id of ["vok-suche", "vorlagen-filter"]) {
    const e = $(id);
    if (e) { e.value = ""; suchStand(e); }
  }
  if (z.gross) kachelGross(null);
  // Auch das Bearbeitungsfeld von 02: dort blieb von Hand geaenderter Text
  // der vorigen Sitzung stehen (Gegenpruefung 28.11.2026).
  for (const feld of ["orig", "prompt", "antwort04", "maskiert-feld", "final"]) {
    const e = $(feld);
    if (e) e.value = "";
  }
  // Auch, was ausserhalb der Felder liegt: der letzte Tipp mit Klartext, der
  // von Hand bearbeitete Endtext und die zuletzt gesetzten Tags, unter denen
  // besonders schuetzenswerte sein koennen (Gegenpruefung 28.11.2026).
  z.finalBearbeitet = null;
  tippWeg();
  try { window.sessionStorage.removeItem(ZULETZT_SPEICHER); }
  catch (e) { /* kein Speicher, nichts zu leeren */ }
  $("fehler").replaceChildren();
}

async function verwerfenOk() {
  // Zwei Verluste, nicht einer: das Woerterbuch UND getippter Text, der noch
  // nie maskiert wurde. Wer eine Seite Text tippt und dann eine Datei ablegt,
  // verloere sonst den Text wortlos — `laufen` ueberschreibt `z.orig` mit dem
  // Inhalt der Datei.
  if (hatWoerterbuch()) {
    return frage(t().verwerfenVok.replace(
      "{}", String(Object.keys(z.antwort.woerterbuch).length)));
  }
  // Getippter Text ohne Lauf. Der Vergleich geht gegen das Feld und nicht
  // gegen `z.orig`, weil das Feld den letzten Tastendruck sicher hat.
  if (($("orig").value || "").trim()) {
    return frage(t().verwerfenText);
  }
  return true;
}

/* Eigene Wache fuer «Neu», weil es das ganze Formular leert.
 *
 * `verwerfenOk` fragt nach dem Woerterbuch und nach Spalte 1 — zu wenig,
 * sobald auch Prompt, Antwort und finaler Text weggeraeumt werden. Wer eine
 * leere Spalte 1 hat, aber eine eingefuegte Antwort, kaeme sonst wortlos
 * um sie.
 */
async function neuOk() {
  // EINE Frage, nicht zwei hintereinander: «Neu» wirft alles weg, und genau
  // das sagt der Satz.
  const weiteres = hatWoerterbuch()
    || ($("orig").value || "").trim()
    || (z.prompt || "").trim()
    || (z.antwort04 || "").trim()
    || (z.final && z.final.text);
  if (weiteres) return frage(t().neuAlles);
  return true;
}

export { abgleichOrig, ANLEITUNG_VERZUG, grossKnoepfeZeichnen, handlungSprung, hatWoerterbuch,
  kachelGross, tagmenuWischAn, verbinde, verwerfenOk, zeichneEinpflegenZeile };
