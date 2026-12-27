// ESLint fuer die Oberflaeche (seit 2.8.0, Gemini Ge10, Qwen Qw2).
//
//     npx --yes eslint@10.16.0 -c tools/eslint.config.mjs
//
// Die Teile unter `app/static/js/` sind Module ohne Buendler. ESLint sieht jede
// Datei einzeln: `no-undef` faengt einen vergessenen Import, `no-unused-vars`
// einen ueberfluessigen. Ob der andere Teil den Namen auch hergibt, prueft diese
// Datei unten selbst und bricht sonst ab: im Browser bliebe die Seite leer.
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
  ...[...html.matchAll(/<script type="module" src="(js\/[^"]+\.js)"><\/script>/g)]
    .map((m) => `app/static/${m[1]}`),
];

const namen = (liste) => liste.split(",").map((n) => n.trim()).filter(Boolean);
const gibt = {};
for (const teil of TEILE) {
  const text = fs.readFileSync(path.join(WURZEL, teil), "utf8");
  gibt[path.basename(teil)] = new Set(
    [...text.matchAll(/^export \{([^}]*)\};$/gm)].flatMap((m) => namen(m[1])));
}
for (const teil of TEILE) {
  const text = fs.readFileSync(path.join(WURZEL, teil), "utf8");
  for (const m of text.matchAll(/^import \{([^}]*)\} from "\.\/([^"]+)";$/gm)) {
    for (const n of namen(m[1])) {
      if (!gibt[m[2]]?.has(n)) throw new Error(`${teil}: ${m[2]} gibt ${n} nicht her`);
    }
  }
}

const BROWSER = Object.fromEntries([
  "window", "document", "navigator", "location", "history", "console",
  "fetch", "XMLHttpRequest", "DOMException", "Response", "Request", "Headers", "FormData", "URL", "URLSearchParams",
  "createImageBitmap", "Blob", "File", "FileReader", "TextEncoder", "TextDecoder", "AbortController",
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
REGELN["no-redeclare"] = "error";
// Auch auf oberster Ebene: was kein Teil benutzt und keiner hergibt, ist tot.
// `_` am Anfang heisst «absichtlich ungenutzt».
REGELN["no-unused-vars"] = ["error", { vars: "all", args: "after-used",
  argsIgnorePattern: "^_", caughtErrors: "none", varsIgnorePattern: "^_" }];
// `verbinde()` war auf 1050 Zeilen gewachsen, und niemand ueberblickte sie mehr.
REGELN["max-lines-per-function"] = ["error", { max: 170, skipComments: true, skipBlankLines: true }];

export default [{
  files: TEILE,
  languageOptions: {
    ecmaVersion: 2024,
    sourceType: "module",
    globals: BROWSER,
  },
  linterOptions: { reportUnusedDisableDirectives: "error" },
  rules: REGELN,
}];
