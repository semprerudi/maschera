// ESLint fuer die Oberflaeche (seit 2.8.0, Gemini Ge10, Qwen Qw2).
//
//     npx --yes eslint@10.16.0 -c tools/eslint.config.mjs
//
// Die Teile unter `app/static/js/` sind gewoehnliche Skripte im selben
// globalen Raum, in der Reihenfolge von `index.html` (kein Buendler, kein
// Modulsystem). ESLint sieht aber jede Datei einzeln. Deshalb liest diese
// Datei die Namen, die ein Teil auf oberster Ebene erklaert, und gibt sie
// den anderen als bekannt mit. Erklaeren zwei Teile denselben Namen, bricht
// sie ab: im Browser waere das ein SyntaxError beim Laden des zweiten.
//
// Die Browser-Schnittstellen stehen ausdruecklich in `BROWSER`: so sieht
// man, was die Oberflaeche ueberhaupt benutzt, und ein Tippfehler in einem
// Namen faellt als `no-undef` auf statt erst beim Klick.
//
// Die Regeln sind die Fehlerklassen aus `eslint:recommended`, keine
// Stilregeln. Ohne Paket `@eslint/js`: so braucht es weder `package.json`
// noch `node_modules` im Baum, nur npx mit fester Fassung.
import fs from "node:fs";
import path from "node:path";

const WURZEL = path.resolve(import.meta.dirname, "..");
const html = fs.readFileSync(path.join(WURZEL, "app/static/index.html"), "utf8");
const TEILE = [
  "app/static/seiten.js",
  ...[...html.matchAll(/<script src="(js\/[^"]+\.js)"><\/script>/g)]
    .map((m) => `app/static/${m[1]}`),
];

const OBEN = /^(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)|^(const|let|var|class)\s+([A-Za-z_$][\w$]*)/gm;
const eigene = {};
const herkunft = {};
for (const teil of TEILE) {
  const text = fs.readFileSync(path.join(WURZEL, teil), "utf8");
  for (const m of text.matchAll(OBEN)) {
    const name = m[1] || m[3];
    if (herkunft[name] && herkunft[name] !== teil) {
      throw new Error(`${name} steht in ${herkunft[name]} und in ${teil}`);
    }
    herkunft[name] = teil;
    eigene[name] = m[2] === "let" || m[2] === "var" ? "writable" : "readonly";
  }
}

const BROWSER = Object.fromEntries([
  "window", "document", "navigator", "location", "history", "console",
  "fetch", "Response", "Request", "Headers", "FormData", "URL", "URLSearchParams",
  "Blob", "File", "FileReader", "TextEncoder", "TextDecoder", "AbortController",
  "setTimeout", "clearTimeout", "setInterval", "clearInterval",
  "requestAnimationFrame", "cancelAnimationFrame", "queueMicrotask",
  "getComputedStyle", "matchMedia", "localStorage", "sessionStorage",
  "ResizeObserver", "MutationObserver", "IntersectionObserver",
  "Event", "CustomEvent", "KeyboardEvent", "MouseEvent", "DOMParser",
  "HTMLElement", "Element", "Node", "NodeFilter", "Range", "Selection",
  "DocumentFragment", "CSS", "performance", "structuredClone", "crypto",
  "alert", "confirm", "prompt", "screen", "devicePixelRatio", "innerWidth",
  "innerHeight", "scrollX", "scrollY", "visualViewport", "Intl", "atob", "btoa",
  "ClipboardItem", "DataTransfer", "Image", "SVGElement", "HTMLInputElement",
  "HTMLTextAreaElement", "HTMLSelectElement", "HTMLButtonElement", "InputEvent",
  "FocusEvent", "PointerEvent", "WheelEvent", "ClipboardEvent", "DragEvent",
  // Ausfuhr fuer die Pruefung am Ende von start.js und das Nachladen von
  // seiten.js in menue.js; beide nur unter Node, im Browser abgefragt.
  "module", "require",
].map((n) => [n, "readonly"]));

const REGELN = Object.fromEntries([
  "constructor-super", "for-direction", "getter-return", "no-async-promise-executor",
  "no-case-declarations", "no-class-assign", "no-compare-neg-zero", "no-cond-assign",
  "no-const-assign", "no-constant-binary-expression", "no-control-regex",
  "no-debugger", "no-delete-var", "no-dupe-args", "no-dupe-class-members",
  "no-dupe-else-if", "no-dupe-keys", "no-duplicate-case", "no-empty-character-class",
  "no-empty-pattern", "no-ex-assign", "no-fallthrough", "no-func-assign",
  "no-global-assign", "no-import-assign", "no-invalid-regexp", "no-irregular-whitespace",
  "no-loss-of-precision", "no-misleading-character-class", "no-new-native-nonconstructor",
  "no-nonoctal-decimal-escape", "no-obj-calls", "no-octal", "no-prototype-builtins",
  "no-self-assign", "no-setter-return", "no-shadow-restricted-names", "no-sparse-arrays",
  "no-this-before-super", "no-undef", "no-unexpected-multiline", "no-unreachable",
  "no-unsafe-finally", "no-unsafe-negation", "no-unsafe-optional-chaining",
  "no-unused-labels", "no-useless-backreference", "no-with", "require-yield",
  "use-isnan", "valid-typeof",
].map((r) => [r, "error"]));
// Eigene Erklaerungen sind fuer die anderen Teile «global»; in der Datei,
// die sie erklaert, ist das kein Wiedererklaeren.
REGELN["no-redeclare"] = ["error", { builtinGlobals: false }];
// Oberste Ebene ist der gemeinsame Raum: was ein Teil erklaert und ein
// anderer benutzt, ist nicht unbenutzt. Geprueft wird innerhalb von
// Funktionen; `_` am Anfang heisst «absichtlich ungenutzt».
REGELN["no-unused-vars"] = ["error", { vars: "local", args: "after-used",
  argsIgnorePattern: "^_", caughtErrors: "none", varsIgnorePattern: "^_" }];

export default [{
  files: TEILE,
  languageOptions: {
    ecmaVersion: 2024,
    sourceType: "script",
    globals: { ...BROWSER, ...eigene },
  },
  linterOptions: { reportUnusedDisableDirectives: "error" },
  rules: REGELN,
}];
