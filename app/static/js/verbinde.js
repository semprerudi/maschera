/* MASCHERA, Oberflaeche: Die Horcher (`verbinde()`), ein Abschnitt je Thema.
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`.
 */

"use strict";

import { $, BEISPIEL, frage, laufBeenden, neuladenErlauben, neuladenErlaubt, t, themaAnwenden,
        z } from "./grund.js";
import { auswahlOderWort, kontextSchliessen, pruefePlatzhalter, schreibfeld, zeichneFeldKontext,
        zeichneKontext } from "./kontext.js";
import { rolltUm, tippWeg, zeichneMaskiert } from "./maskentext.js";
import { finalText, zeichneHinweise, zeichneVokabular } from "./karten.js";
import { antwortEinfuegen, antwortUebernehmen, einstFiltern, GROESSEN, schriftAnwenden, SCHRIFTEN,
        THEMEN, vorlagenAuf, vorlageNehmen, vorlagenMenuSetzen,
        vorlageSpeichern } from "./einstellungen.js";
import { imEigenenFenster, zeichneDienstmenu } from "./menue.js";
import { ansichtWaehlen, fokusOhneSprung, kiSperreZeigen, reiterWaehlen, reiterZeigen,
        rollBehaelter, schrittMitteMarkieren, spracheWaehlen, springeZu, verlaufGefolgt,
        vorschauVorgabe, zeichne } from "./ansicht.js";
import { schieneEinrichten, vorschauFolgt } from "./rollbalken.js";
import { warteAbbrechen } from "./warten.js";
import { dokumentHerunter, laufen } from "./lauf.js";
import { verbindeAblage } from "./ablage.js";
import { verbindeDialoge, verbindeEinstellungen } from "./verbinde_dialoge.js";
import { inZwischenablage, menuStellen, verbindeMenues,
        verbindeSenden } from "./verbinde_senden.js";
import { BLITZ_DAUER, kachelGross, UEBERNAHME_DAUER } from "./grosskachel.js";
import { allesLeeren, einpflegen, hatWoerterbuch, neuOk, verwerfenOk } from "./leeren.js";
import { textHerunter, vokabularEinlesen, vokabularSichern } from "./vokabular.js";
import { ablegenAlle, dateiZurueck } from "./dateien.js";
import { fussEinpassenBald, tagsMerken } from "./start.js";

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

/* 01: Text, Beispiel, Neu, Kopieren, Datei waehlen. */
function verbindeText() {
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
}

/* Sprache und Rechtsklick. */
function verbindeKontextmenue() {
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
}

/* Kopfzeile, Schrittleiste, Rollbalken. */
function verbindeRahmen() {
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
}

/* Kacheln, Vorschau und Menues, die beim Rollen mitgehen. */
function verbindeKacheln() {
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
}

/* 02, 04 und 05 von Hand aendern, uebernehmen, einpflegen. */
function verbindeKorrektur() {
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
}

/* Darstellung, Leeren, Herunterladen, Vorlagen, Vokabular. */
function verbindeLeisten() {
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
}

/* Neu laden und die Seite verlassen. */
function verbindeVerlassen() {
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

/* Alle Horcher anmelden. Die Folge zaehlt: haengen zwei am selben Ziel (Escape
 * am Dokument), kommt der frueher angemeldete zuerst dran. */
function verbinde() {
  verbindeText();
  verbindeAblage();
  verbindeKontextmenue();
  verbindeRahmen();
  verbindeKacheln();
  verbindeDialoge();
  verbindeEinstellungen();
  verbindeKorrektur();
  verbindeMenues();
  verbindeSenden();
  verbindeLeisten();
  verbindeVerlassen();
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

export { abgleichOrig, handlungSprung, tagmenuWischAn, verbinde, zeichneEinpflegenZeile };
