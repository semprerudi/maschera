/* Die Skripte der Oberflaeche, in der Reihenfolge von `index.html`.
 *
 * Seit 2.7.0 ist `maschera.js` in Teile unter `app/static/js/` zerlegt.
 * `laden()` fuehrt sie aus wie der Browser: gewoehnliche Skripte im selben
 * globalen Raum (`vm.runInThisContext`), `seiten.js` davor. Das Gegenstueck
 * in Python ist `tools/oberflaeche_quelle.py`.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

function dateien(wurzel) {
  const html = fs.readFileSync(
    path.join(wurzel, "app/static/index.html"), "utf8");
  const teile = [...html.matchAll(/<script src="(js\/[^"]+\.js)"><\/script>/g)]
    .map((m) => path.join(wurzel, "app/static", m[1]));
  if (!teile.length) throw new Error("index.html laedt keine Teile aus js/");
  return teile;
}

function text(wurzel) {
  return dateien(wurzel).map((p) => fs.readFileSync(p, "utf8")).join("\n");
}

/* Fuehrt `seiten.js` und die Teile aus und gibt die Ausfuhr fuer die
 * Pruefung zurueck (`module.exports` am Ende von `start.js`). */
function laden(wurzel) {
  const vorher = globalThis.module;
  globalThis.module = { exports: {} };
  try {
    for (const p of [path.join(wurzel, "app/static/seiten.js"),
                     ...dateien(wurzel)]) {
      vm.runInThisContext(fs.readFileSync(p, "utf8"), { filename: p });
    }
    return globalThis.module.exports;
  } finally {
    globalThis.module = vorher;
  }
}

module.exports = { dateien, text, laden };
