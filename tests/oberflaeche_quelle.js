/* Die Module der Oberflaeche fuer die Pruefung mit der DOM-Attrappe.
 *
 * `laden()` nimmt `import` und `export` heraus und fuehrt alle Teile im selben
 * globalen Raum aus: die Pruefung will Funktionen einzeln rufen und ersetzen,
 * und an ein Modul kommt man von aussen nicht heran. Dass die Module zueinander
 * passen, pruefen ESLint (`tools/eslint.config.mjs`) und der echte Browser
 * (`test_browser.py`). Das Gegenstueck in Python ist `tools/oberflaeche_quelle.py`.
 */
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

function dateien(wurzel) {
  const html = fs.readFileSync(
    path.join(wurzel, "app/static/index.html"), "utf8");
  const teile = [...html.matchAll(/<script type="module" src="(js\/[^"]+\.js)"><\/script>/g)]
    .map((m) => path.join(wurzel, "app/static", m[1]));
  if (!teile.length) throw new Error("index.html laedt keine Teile aus js/");
  return teile;
}

function text(wurzel) {
  return dateien(wurzel).map((p) => fs.readFileSync(p, "utf8")).join("\n");
}

const EINFUHR = /^import (?:\{[^}]*\} from )?"[^"]+";$|^export \{[^}]*\};$/gm;

/* Fuehrt `seiten.js` und die Teile aus. Zurueck kommt ein Zugriff auf jeden
 * Namen der obersten Ebene; `zustand` ist `z`. Ein Name, den es nicht gibt,
 * wirft. Zuweisen ersetzt ihn, wo er mit `let` steht. */
function laden(wurzel) {
  for (const p of [path.join(wurzel, "app/static/seiten.js"),
                   ...dateien(wurzel)]) {
    // Zeilen behalten, damit eine Fehlermeldung auf die richtige zeigt.
    const code = fs.readFileSync(p, "utf8")
      .replace(EINFUHR, (m) => m.replace(/[^\n]/g, ""));
    vm.runInThisContext(code, { filename: p });
  }
  return new Proxy({}, {
    get: (_, name) => vm.runInThisContext(name === "zustand" ? "z" : String(name)),
    set: (_, name, wert) => {
      vm.runInThisContext(`(w) => { ${String(name)} = w; }`)(wert);
      return true;
    },
  });
}

module.exports = { dateien, text, laden };
