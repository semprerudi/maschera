/* Testprotokoll und «Fehler melden» auf der Teststufe.
 *
 * Rueckmeldung 14.12.2026: auf maschera-test einen Fehler mit Text, beliebig
 * vielen Bildschirmfotos und einem Protokoll melden; die Meldung liegt danach
 * auf dem Testserver, Claude Code holt sie und loescht sie wieder.
 *
 * ⚠️ DAS PROTOKOLL FUEHRT KEINE INHALTE. Es haelt fest, WAS geschah, nie
 * WOMIT: Endpunkt, Status, Dauer, Fehlerschluessel, Dateiendung und Groesse,
 * dazu Fehler des Skripts. Kein Text, kein Wert, kein Dateiname (der traegt
 * oft einen Namen, siehe 13.12.2026), kein Woerterbuch. Von den Werten einer
 * Fehlerantwort nur die, die nichts verraten (`WERTE_ERLAUBT`): der Platzhalter
 * und der Teil einer Datei, nie der Wert dahinter.
 *
 * Gesendet wird nur auf Klick, und das Formular zeigt vorher, was mitgeht.
 * Auf jeder Fassung ohne Meldefach (alle, die hinausgehen) bleibt es beim
 * bisherigen Weg ueber GitHub (`fehlerMeldenZeigen`).
 *
 * Teil von `app/static/js/`; Begruendung in
 * `grund.js`. Frueh geladen, damit der Mantel um `fetch`
 * liegt, bevor `start.js` die ersten Anfragen stellt.
 */

"use strict";

import { $, el, fehlerText, serverFehler, t, z } from "./grund.js";
import { zeichenSinnbild } from "./sinnbilder.js";
import { dialogVonOben } from "./einstellungen.js";
import { seitenKopf } from "./menue.js";
import { gestapelt } from "./ansicht.js";

const PROTOKOLL = [];
const PROTOKOLL_HOECHSTENS = 300;
const WERTE_ERLAUBT = ["platzhalter", "teil", "anzahl", "seiten", "status"];
const MELDEBILDER = {
  bild: ["M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z",
         "M8.5 10a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z", "m21 15-5-5L5 21"],
  senden: ["m22 2-7 20-4-9-9-4Z", "M22 2 11 13"],
  datei: ["M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9Z", "M14 3v6h6"],
  weg: ["M18 6 6 18", "m6 6 12 12"],
};

function protokoll(art, angaben) {
  const eintrag = { zeit: new Date().toISOString().slice(11, 23), art: String(art) };
  for (const [k, v] of Object.entries(angaben || {})) {
    if (typeof v === "number" || typeof v === "boolean") eintrag[k] = v;
    else if (typeof v === "string") eintrag[k] = v.slice(0, 200);
  }
  PROTOKOLL.push(eintrag);
  if (PROTOKOLL.length > PROTOKOLL_HOECHSTENS) PROTOKOLL.shift();
}

/* Was in der Anfrage steckt, ohne Inhalt: Endung und Groesse je Datei. */
function protokollKoerper(body) {
  const teile = [];
  if (typeof FormData === "function" && body instanceof FormData) {
    for (const [k, v] of body.entries()) {
      if (typeof File === "function" && v instanceof File) {
        const endung = (/\.([a-z0-9]{1,6})$/i.exec(v.name || "") || [])[1] || "";
        teile.push(`${k}=.${endung.toLowerCase()}:${v.size}`);
      } else {
        teile.push(`${k}:${String(v).length}`);
      }
    }
  } else if (typeof body === "string") {
    teile.push(`json:${body.length}`);
  }
  return teile.join(" ");
}

/* Jede Anfrage an /api/ und /v1/ im Protokoll, ausser dem Nachfragen nach
 * dem Fortschritt. Ein Mantel um `fetch`, einmal beim Laden gelegt. */
function protokollEinrichten() {
  if (typeof window === "undefined" || window.__protokollMantel
      || typeof window.fetch !== "function") return;
  window.__protokollMantel = true;
  const echt = window.fetch.bind(window);
  window.fetch = async (url, opt) => {
    const pfad = String(url || "");
    const mit = /^\/(api|v1)\//.test(pfad) && !/\/api\/(fortschritt|zustand)$/.test(pfad);
    if (!mit) return echt(url, opt);
    const t0 = Date.now();
    const eintrag = { methode: (opt && opt.method) || "GET",
                      pfad: pfad.split("?")[0],
                      anfrage: protokollKoerper(opt && opt.body) };
    try {
      const a = await echt(url, opt);
      eintrag.status = a.status;
      eintrag.ms = Date.now() - t0;
      if (!a.ok) {
        const d = await a.clone().json().catch(() => ({}));
        if (d && d.fehler_schluessel) eintrag.fehler = d.fehler_schluessel;
        for (const k of WERTE_ERLAUBT) {
          const w = d && d.fehler_werte && d.fehler_werte[k];
          if (typeof w === "string" || typeof w === "number") eintrag[k] = w;
        }
      }
      protokoll("anfrage", eintrag);
      return a;
    } catch (e) {
      eintrag.ms = Date.now() - t0;
      eintrag.abbruch = e && e.name ? e.name : "Fehler";
      protokoll("anfrage", eintrag);
      throw e;
    }
  };
  window.addEventListener("error", (e) => {
    protokoll("skriptfehler", { meldung: String(e.message || ""),
                                ort: `${String(e.filename || "").split("/").pop()}:${e.lineno || 0}` });
  });
  window.addEventListener("unhandledrejection", (e) => {
    const r = e && e.reason;
    protokoll("versprechen", { meldung: String((r && (r.name || r.message)) || r || "") });
  });
}
protokollEinrichten();

/* Der Zustand der Oberflaeche zum Zeitpunkt der Meldung, ohne Inhalt. */
function protokollStand() {
  return {
    fenster: `${window.innerWidth}x${window.innerHeight}`,
    gestapelt: typeof gestapelt === "function" ? gestapelt() : null,
    sprache: z.sprache,
    thema: document.documentElement.getAttribute("data-thema") || "",
    datei: z.datei ? ((/\.([a-z0-9]{1,6})$/i.exec(z.datei.name || "") || [])[1] || "") : "",
    tags: z.dokumentTags,
    maskiert: !!z.antwort,
    eintraege: PROTOKOLL.slice(),
  };
}

function meldungMoeglich() {
  return !!(z.zustand && z.zustand.meldungen === true);
}

/* Das Formular. Bilder und Testdateien kommen ueber «Bilder oder Dateien
 * hinzufuegen», Ablegen oder Einfuegen (Strg+V); jedes laesst sich wieder
 * entfernen. Bilder gehen als `bild` mit Vorschau, alles andere seit
 * 3.0.0 als `datei` mit Name und Groesse. */
function meldungGroesse(n) {
  return n < 1024 ? `${n} B` : n < 1048576 ? `${Math.round(n / 1024)} KB`
    : `${(n / 1048576).toFixed(1)} MB`;
}

function testMeldungZeigen() {
  const st = t();
  $("seite-titel").textContent = st.mFehler;
  const rumpf = $("seite-rumpf");
  rumpf.replaceChildren();
  rumpf.append(seitenKopf(st));
  rumpf.append(el("p", "seite-p", st.meldungEinleitung));
  const feld = el("textarea", "meldung-text");
  feld.id = "meldung-text";
  feld.rows = 6;
  feld.placeholder = st.meldungPlatzhalter;
  feld.setAttribute("aria-label", st.meldungPlatzhalter);
  rumpf.append(feld);

  const bilder = [];
  const dateien = [];
  const reihe = el("div", "meldung-bilder");
  reihe.id = "meldung-bilder";
  const zeichneBilder = () => {
    reihe.replaceChildren();
    bilder.forEach((datei, i) => {
      const kachel = el("div", "meldung-bild");
      // Gezeichnet, nicht als <img>: die CSP laesst Bilder nur vom eigenen
      // Server zu (`img-src 'self'`), und eine `blob:`-Adresse blieb leer. Eine Leinwand braucht keine
      // Ausnahme in der CSP.
      const img = el("canvas");
      img.setAttribute("aria-hidden", "true");
      if (typeof window.createImageBitmap === "function") {
        window.createImageBitmap(datei).then((bm) => {
          const k = Math.min(1, 192 / bm.width, 144 / bm.height);
          img.width = Math.max(1, Math.round(bm.width * k));
          img.height = Math.max(1, Math.round(bm.height * k));
          img.getContext("2d").drawImage(bm, 0, 0, img.width, img.height);
          bm.close();
        }).catch(() => {});
      }
      const weg = el("button", "kreuz meldung-weg");
      weg.type = "button";
      weg.title = st.meldungBildWeg;
      weg.setAttribute("aria-label", st.meldungBildWeg);
      weg.append(zeichenSinnbild("weg", MELDEBILDER));
      weg.addEventListener("click", () => { bilder.splice(i, 1); zeichneBilder(); });
      kachel.append(img, weg);
      reihe.append(kachel);
    });
    dateien.forEach((datei, i) => {
      const kachel = el("div", "meldung-datei");
      const weg = el("button", "kreuz meldung-weg");
      weg.type = "button";
      weg.title = st.meldungBildWeg;
      weg.setAttribute("aria-label", st.meldungBildWeg);
      weg.append(zeichenSinnbild("weg", MELDEBILDER));
      weg.addEventListener("click", () => { dateien.splice(i, 1); zeichneBilder(); });
      kachel.append(zeichenSinnbild("datei", MELDEBILDER),
                    el("span", "meldung-dateiname", String(datei.name || "")),
                    el("span", "meldung-dateigroesse", meldungGroesse(datei.size || 0)), weg);
      reihe.append(kachel);
    });
  };
  // Bilder, die der Dienst als Bild erkennt, mit Vorschau; alles andere als
  // Testdatei.
  const nimm = (liste) => {
    for (const f of liste || []) {
      if (!f) continue;
      if (/^image\/(png|jpeg|gif|webp)$/.test(f.type || "")) bilder.push(f);
      else dateien.push(f);
    }
    zeichneBilder();
  };
  const wahl = el("input");
  wahl.type = "file";
  wahl.multiple = true;
  wahl.hidden = true;
  wahl.addEventListener("change", () => { nimm(wahl.files); wahl.value = ""; });
  const hinzu = el("button", "tat neben");
  hinzu.type = "button";
  hinzu.id = "knopf-meldung-bild";
  hinzu.append(zeichenSinnbild("bild", MELDEBILDER), el("span", null, st.meldungBilder));
  hinzu.addEventListener("click", () => wahl.click());
  const ablage = el("div", "meldung-ablage");
  ablage.append(hinzu, el("span", "meldung-tipp", st.meldungBilderTipp), wahl);
  ablage.addEventListener("dragover", (e) => { e.preventDefault(); e.stopPropagation(); });
  ablage.addEventListener("drop", (e) => {
    e.preventDefault();
    e.stopPropagation();
    nimm(e.dataTransfer && e.dataTransfer.files);
  });
  // Einfuegen aus der Zwischenablage, solange das Formular offen ist.
  rumpf.addEventListener("paste", (e) => {
    const stuecke = [...((e.clipboardData && e.clipboardData.items) || [])]
      .filter((x) => x.kind === "file").map((x) => x.getAsFile());
    if (stuecke.length) { e.preventDefault(); nimm(stuecke); }
  });
  rumpf.append(ablage, reihe);

  const auf = el("details", "meldung-protokoll");
  auf.append(el("summary", null, st.meldungProtokoll));
  const pre = el("pre", "systeminfo");
  pre.id = "meldung-protokoll";
  auf.addEventListener("toggle", () => {
    if (auf.open) pre.textContent = JSON.stringify(protokollStand(), null, 1);
  });
  auf.append(pre);
  rumpf.append(auf);

  const bescheid = el("p", "seite-p meldung-bescheid");
  bescheid.id = "meldung-bescheid";
  bescheid.setAttribute("aria-live", "polite");
  const senden = el("button", "tat haupt");
  senden.type = "button";
  senden.id = "knopf-meldung-senden";
  senden.append(zeichenSinnbild("senden", MELDEBILDER), el("span", null, st.meldungSenden));
  senden.addEventListener("click", async () => {
    if (!feld.value.trim() && !bilder.length && !dateien.length) {
      bescheid.textContent = st.meldungLeer;
      return;
    }
    const f = new FormData();
    f.append("text", feld.value);
    f.append("protokoll", JSON.stringify(protokollStand()));
    for (const b of bilder) f.append("bild", b, b.name || "bild");
    for (const d of dateien) f.append("datei", d, d.name || "datei");
    senden.disabled = true;
    bescheid.textContent = st.meldungSendet;
    try {
      const a = await fetch("/api/meldung", { method: "POST", body: f });
      const d = await a.json().catch(() => ({}));
      if (!a.ok) throw serverFehler(d, a.status);
      bescheid.textContent = st.meldungDanke.replace("{kennung}", String(d.kennung || ""));
      feld.value = "";
      bilder.length = 0;
      dateien.length = 0;
      zeichneBilder();
    } catch (e) {
      bescheid.textContent = fehlerText(e);
    } finally {
      senden.disabled = false;
    }
  });
  const zeile = el("div", "fehler-knoepfe");
  zeile.append(senden);
  rumpf.append(zeile, bescheid);
  dialogVonOben($("seite"), rumpf);
  feld.focus();
}

export { meldungMoeglich, protokoll, testMeldungZeigen };
