/* MASCHERA, Oberflaeche: Horcher fuer Prompt, Splitknoepfe und Senden.
 */

"use strict";

import { $, t, z } from "./grund.js";
import { ausgehend } from "./karten.js";
import { dienstJetzt } from "./einstellungen.js";
import { burgerAuf, dienstOeffnenAlsVerweis, dienstUeberVerweis } from "./menue.js";
import { sendeBeschriftung, zeichne } from "./ansicht.js";
import { pfeilWeg, tabWeg } from "./tastenweg.js";
import { handlungSprung } from "./verbinde.js";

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

/* Prompt, die Menues an den Splitknoepfen, Tastatur. */
function verbindeMenues() {
  $("prompt").addEventListener("input", (e) => {
    z.prompt = e.target.value;
    zeichne();
  });

  $("knopf-kopieren-prompt").addEventListener("click", () => {
    if (z.prompt.trim()) inZwischenablage(z.prompt, "kopieren-prompt-text");
  });
  // Kein eigener Kopierknopf fuer «Das geht hinaus» mehr (seit 2.1): der
  // Sendeknopf kopiert genau diesen Text.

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
}

/* Kopieren und den Dienst oeffnen. */
function verbindeSenden() {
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
}

export { inZwischenablage, menuStellen, verbindeMenues, verbindeSenden };
