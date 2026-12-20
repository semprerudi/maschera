"""Was das Fenster beim Start zeigt und einrichtet: Startseite mit Texten in
vier Sprachen, Fehlerseite, Fassung, Berechtigungen, Downloads.

Seit 2.7.0 eine eigene Datei, vorher in `fenster.py` (Gesamtanalyse G3).
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


# Die Zwischenablage darf das Fenster nicht toeten.
#
# pywebview uebergibt fuer Berechtigungsanfragen nackte Zahlen (`1`, `2`).
# PyQt6 nimmt fuer Aufzaehlungen keine Zahlen mehr an und wirft — und eine
# Python-Ausnahme in einem Qt-Slot beendet den Prozess mit `abort()`:
#
#     File ".../webview/platforms/qt.py", in onFeaturePermissionRequested
#         self.setFeaturePermission(url, feature, 2)
#     TypeError: argument 3 has unexpected type 'int'
#
# Qt 6.8+ fragt fuer `navigator.clipboard` eine Berechtigung an. Ohne diese
# Ersetzung stirbt das Fenster am ersten Kopierknopf.
#
# Die Zwischenablage wird ERLAUBT — sie ist der Weg, auf dem dieses Werkzeug
# arbeitet. Sie zu verweigern tauschte den Absturz gegen einen stillen
# Fehlschlag. Kamera und Mikrofon dagegen werden VERWEIGERT: ein Werkzeug,
# das nichts sendet, hat dort nichts zu suchen.
ERLAUBT = ("ClipboardReadWrite",)


def fassung_lesen() -> str:
    """Die Fassungsnummer aus `app/serve.py`, ohne `serve` zu importieren.

    Der Import von `serve` zieht torch und transformers nach — Sekunden, die
    erst NACH dem Fenster vergehen sollen. Gelesen wird trotzdem aus der
    einen Quelle, wie in `tools/paket/fassung.fish`.
    """
    try:
        text = (Path(__file__).resolve().parent / "serve.py").read_text(
            encoding="utf-8")
        treffer = re.search(r'^VERSION = "([^"]+)"', text, re.M)
        return treffer.group(1) if treffer else ""
    except OSError:
        return ""


# DAS STARTFENSTER.
#
# Das Laden des Modells dauert mehrere Sekunden. Schneller wird das nicht,
# aber es darf nicht SCHWEIGEN. Deshalb steht das Fenster sofort da und
# traegt diese Seite; das Modell laedt dahinter. Ist es bereit, wird auf
# die Oberflaeche umgeschaltet.
#
# Kein Fortschrittsbalken, sondern eine ruhige Bewegung: wie lange das
# Laden dauert, weiss niemand, und eine Prozentzahl waere erfunden.
#
# «Lokale Maskierung», nicht «Pseudonymisierung»: nach aussen heisst es
# Maskierung; dass das Verfahren fachlich eine Pseudonymisierung ist, steht
# in SPEC.md. Die Quelle desselben Satzes fuer den Schreibtisch ist
# `tools/paket/maschera.desktop`.
#
# Alles eingebettet: kein Nachladen von aussen, auch nicht die Schrift. In
# diesen Sekunden gibt es noch keinen Server, von dem etwas kommen koennte.
STARTSEITE = """<!doctype html>
<html__THEMA__ lang="de"><head><meta charset="utf-8"><title>MASCHERA</title>
<style>
  /* Dieser Bildschirm ist eigenes HTML in Python und wird weder von
     `maschera.css` noch von den Farbpruefungen fuer Blatt und Skript
     erfasst. Deshalb hier dieselbe Bauart wie im Blatt: Marken oben,
     zwei Einhaengepunkte darunter, EINE Liste. `test_fenster.py`
     Punkt 19 verlangt beide. */
  :root{--grund:#fff;--schrift:#1d1f20;--matt:#5c5c60;--leise:#8c8c90;
        --balken:#e7e7ea;--balkenkante:#b7b7ba;--balkenzug:#24523a;
        --aufschrift:#fff;--fehler:#c0392b}
  @media (prefers-color-scheme: dark){
    :root:not([data-thema="hell"]){
      --grund:#1a1917;--schrift:#ece9e3;--matt:#a5a29b;--leise:#7d7972;
      --balken:#2b2a27;--balkenkante:#423f3b;--balkenzug:#4e9a6c;
      --aufschrift:#12211a;--fehler:#e8836f}}
  :root[data-thema="dunkel"]{
    --grund:#1a1917;--schrift:#ece9e3;--matt:#a5a29b;--leise:#7d7972;
    --balken:#2b2a27;--balkenkante:#423f3b;--balkenzug:#4e9a6c;
    --aufschrift:#12211a;--fehler:#e8836f}
  html,body{height:100%;margin:0}
  body{display:flex;align-items:center;justify-content:center;
       background:var(--grund);color:var(--schrift);
       font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
  /* `width:100%` UND `box-sizing`: `max-width:26rem` sind 416 px, und
     ein Polster von zweimal 2rem obendrauf ragte aus einem
     Widget-Fenster von 380 px hinaus. */
  .mitte{display:flex;flex-direction:column;align-items:center;gap:1.25rem;
         width:100%;max-width:26rem;box-sizing:border-box;
         padding:2rem 1.25rem;text-align:center}
  .zeile{display:flex;align-items:center;gap:1.25rem}
  svg{display:block;width:4.5rem;height:auto;max-width:100%}
  .marke{font-size:2.25rem;letter-spacing:.1em;font-weight:400}
  .marke b{font-weight:700}
  /* ⚠️ LINKSBUENDIG, nicht mittig. `.mitte` zentriert alles, und damit
     stand der Satz mittig zur Wortmarke statt unter ihrem ersten
     Buchstaben — er ragte links darueber hinaus und sah verrissen aus.
     Die Maske steht daneben, die zwei Zeilen darunter beginnen an
     derselben Kante. */
  .zeile > div{text-align:left}
  /* ⚠️ KEIN `white-space:nowrap` mehr. Es stand hier, damit der Satz
     neben der Maske auf einer Zeile bleibt — und machte ihn im schmalen
     Fenster zur festen Mindestbreite, gegen die kein Umbruch half. Wo es
     eng wird, stapelt die Zeile ohnehin (siehe unten); dann darf der Satz
     brechen. */
  .satz{margin:.25rem 0 0;font-size:.875rem;color:var(--matt)}
  .balken{width:100%;height:.5rem;background:var(--balken);
          border:1px solid var(--balkenkante);overflow:hidden}
  .balken i{display:block;height:100%;width:32%;background:var(--balkenzug);
            animation:wandern 1.5s ease-in-out infinite}
  @keyframes wandern{0%{transform:translateX(-110%)}
                     50%{transform:translateX(220%)}
                     100%{transform:translateX(-110%)}}
  p{margin:0;font-size:.9375rem;color:var(--matt);line-height:1.5}
  /* Der Satz unter dem Balken ist Beiwerk: kleiner und mit Abstand, sonst
     klebt er am Balken und wirkt wie dessen Beschriftung. */
  #t_laden{margin-top:1.5rem;font-size:.8125rem;line-height:1.6}
  .fassung{font-size:.8125rem;color:var(--leise)}
  @media (prefers-reduced-motion: reduce){
    .balken i{animation:none;width:100%;opacity:.5}}
  /* ⚠️ SCHMAL WIRD GESTAPELT, wie beim Startbild der Oberflaeche und an
     derselben Grenze (33em). Maske neben Wortmarke braucht rund 400 px;
     der Widget-Modus hat 380. Dann steht die Maske oben und die Marke
     darunter, und die linksbuendige Ausrichtung der zwei Zeilen wird
     mittig — sie richtet sich sonst an einer Kante aus, die es
     gestapelt nicht mehr gibt. */
  @media (max-width:33em){
    .mitte{padding:1.25rem;gap:1rem}
    .zeile{flex-direction:column;gap:.75rem}
    .zeile > div{text-align:center}
    svg{width:3.5rem}
    .marke{font-size:1.75rem}
    .satz{font-size:.8125rem}}

  /* Das Onboarding ist KEIN zweiter Bildschirm, sondern derselbe: Maske,
     Wortmarke und Fassung bleiben stehen, und nur der Block dazwischen
     wechselt. */
  [hidden]{display:none !important}
  .schritt{display:flex;flex-direction:column;gap:1rem;width:100%;
           text-align:left}
  .titel{font-size:1.125rem;font-weight:600;margin:0}
  /* `overflow-wrap:anywhere` und nicht `word-break:break-all`: das
     zweite bricht JEDES Wort an jeder Stelle, mitten im Namen.
     `anywhere` bricht erst, wenn ein Wort wirklich nicht passt.
     Kein Blocksatz: die Spalte ist rund vierzig Zeichen breit, und ohne
     Silbentrennung reisst Blocksatz Loecher. Auf Silbentrennung ist
     kein Verlass — Chromium laedt dafuer Woerterbuecher nach, und
     dieses Programm laedt nichts nach. */
  .fein{font-size:.8125rem;color:var(--leise);overflow-wrap:anywhere;
        margin:0;line-height:1.45}
  .fein b{font-weight:600;color:var(--matt)}
  .warn{font-size:.875rem;color:var(--matt);margin:0;line-height:1.55}
  /* Die Frage und die Kosten stehen zusammen und tragen die Farbe des
     Textes, nicht die des Beiwerks — sie sind das, worauf geantwortet
     wird. */
  .frage{color:var(--schrift);border-left:2px solid var(--balkenkante);
         padding-left:.75rem}
  .schritt{gap:.875rem}
  .knopfzeile{display:flex;gap:.5rem;justify-content:flex-end;
              flex-wrap:wrap}
  button{font:inherit;font-size:.9375rem;padding:.5rem 1rem;
         border:1px solid var(--balkenkante);background:var(--balken);
         color:var(--schrift);cursor:pointer}
  button:hover{border-color:var(--matt)}
  button.haupt{background:var(--balkenzug);border-color:var(--balkenzug);
               color:var(--aufschrift);font-weight:600}
  button:disabled{opacity:.5;cursor:default}
  /* Der Sprachschalter: vier Kuerzel, das gewaehlte hervorgehoben. */
  .sprachen{display:flex;gap:.375rem;flex-wrap:wrap;align-items:center}
  .sprachen button{padding:.3125rem .625rem;font-size:.8125rem;
                   text-transform:uppercase;letter-spacing:.05em}
  .sprachen button[aria-pressed="true"]{background:var(--balkenzug);
                                        border-color:var(--balkenzug);
                                        color:var(--aufschrift)}
  /* ⚠️ Der Fortschritt ist ein ANDERER Balken als der wandernde oben:
     dieser zeigt einen Anteil und darf sich nicht bewegen, wenn nichts
     geschieht. Ein Balken, der laeuft, waehrend nichts passiert, ist
     eine Anzeige, die luegt. */
  .fortschritt{width:100%;height:.5rem;background:var(--balken);
               border:1px solid var(--balkenkante);overflow:hidden}
  .fortschritt i{display:block;height:100%;width:0;
                 background:var(--balkenzug);transition:width .2s linear}
  /* Ueber eine Marke, nicht als Literal (Punkt 19): ein Literal waere
     beim naechsten Farbwechsel die Stelle, die niemand findet. */
  .fehler{font-size:.875rem;color:var(--fehler);margin:0;
          line-height:1.5}
</style></head><body>
<div class="mitte">
  <div class="zeile">
    __MASKE__
    <div>
      <div class="marke">MAS<b>CH</b>ERA</div>
      <p class="satz" id="unter">__SATZ__</p>
    </div>
  </div>

  <!-- Der Ladebildschirm. Bei einem gewoehnlichen Start das Einzige,
       was zu sehen ist. -->
  <div id="s_laden">
    <div class="balken"><i></i></div>
    <p id="t_laden">__LADEN__<br>__ERSTER__</p>
  </div>

  <!-- Willkommen: nur beim allerersten Start und wenn das Modell fehlt. -->
  <div id="s_willkommen" class="schritt" hidden>
    <p class="titel" id="t_wtitel"></p>
    <p class="warn" id="t_wtext"></p>
    <div class="sprachen" id="sprachen"></div>
    <div class="knopfzeile">
      <button class="haupt" id="k_weiter"></button>
    </div>
  </div>

  <!-- Das fehlende Modell. -->
  <div id="s_modell" class="schritt" hidden>
    <p class="titel" id="t_mtitel"></p>
    <p class="warn" id="t_mtext"></p>
    <p class="fein"><span id="t_quelle"></span></p>
    <p class="fein"><span id="t_ziel"></span></p>
    <p class="warn" id="t_danach"></p>
    <p class="warn frage" id="t_kosten"></p>
    <div class="fortschritt" id="fortschritt" hidden><i></i></div>
    <p class="warn" id="t_stand" hidden></p>
    <p class="fehler" id="t_fehler" hidden></p>
    <div class="knopfzeile">
      <button id="k_spaeter"></button>
      <button class="haupt" id="k_holen"></button>
    </div>
  </div>

  <div class="fassung">v__FASSUNG__</div>
</div>
<script>
/* ⚠️ ALLE VIER SPRACHEN LIEGEN IN DER SEITE. Der Schalter wechselt
   sofort und ohne Neuladen — wer die Sprache umstellt, will nicht einen
   Moment lang auf einen weissen Bildschirm sehen. Python bekommt die
   Wahl trotzdem, damit sie ueber den Start hinaus gilt. */
const SAETZE = __SAETZE__;
const ORTE   = __ORTE__;
let sprache  = "__SPRACHE__";
let letzterFehler = null;
let laeuft = false;

function schritt(name) {
  for (const s of ["s_laden", "s_willkommen", "s_modell"]) {
    document.getElementById(s).hidden = (s !== name);
  }
}

function setzen(id, wert) { document.getElementById(id).textContent = wert; }

/* Etikett fett, Wert daneben — beides ueber Knoten, nie `innerHTML`. */
function zeile(id, etikett, wert) {
  const e = document.getElementById(id);
  e.textContent = "";
  const b = document.createElement("b");
  b.textContent = etikett + " ";
  e.append(b, wert);
}

function malen() {
  const s = SAETZE[sprache];
  document.documentElement.lang = sprache;
  setzen("unter", s.unter);
  document.getElementById("t_laden").innerHTML = "";
  document.getElementById("t_laden").append(s.laden, document.createElement("br"), s.erster);
  setzen("t_wtitel", s.w_titel);
  setzen("t_wtext", s.w_text);
  setzen("k_weiter", s.w_weiter);
  setzen("t_mtitel", s.m_titel);
  setzen("t_mtext", s.m_text.replace("{name}", ORTE.name).replace("{gb}", ORTE.gb));
  /* ⚠️ NICHT DIE GANZE ADRESSE. `https://` und `/resolve/<Stand>` sagen dem
     Leser nichts und kosten zwei Zeilen; was zaehlt, ist das
     Repositorium. Beim Ziel wird das Heimatverzeichnis zu `~` — dieselbe
     Angabe, halb so lang. Gekuerzt wird nur, was ohnehin jeder kennt. */
  zeile("t_quelle", s.m_quelle, ORTE.quelle_kurz);
  zeile("t_ziel", s.m_ziel, ORTE.ziel_kurz);
  setzen("t_danach", s.m_danach);
  setzen("t_kosten", s.m_kosten.replace("{gb}", ORTE.gb));
  setzen("k_holen", s.m_holen);
  setzen("k_spaeter", laeuft ? s.m_abbrechen : s.m_spaeter);
  for (const k of document.querySelectorAll("#sprachen button")) {
    k.setAttribute("aria-pressed", String(k.dataset.spr === sprache));
  }
  if (letzterFehler) {
    document.getElementById("t_fehler").textContent = fehlersatz();
  }
}

/* ⚠️ `createElement` und `textContent`, nie `innerHTML` mit Werten. Hier
   kommen `quelle` und `ziel` aus einer Datei auf der Platte — dieselbe
   Regel wie in `app/static/js/`, und sie kennt keine Ausnahme. */
for (const code of ["de", "fr", "it", "en"]) {
  const k = document.createElement("button");
  k.textContent = code;
  k.dataset.spr = code;
  k.onclick = () => { sprache = code; malen();
                      if (window.pywebview) pywebview.api.sprache(code); };
  document.getElementById("sprachen").append(k);
}

document.getElementById("k_weiter").onclick = () => {
  if (ORTE.fehlt) { schritt("s_modell"); }
  else { schritt("s_laden"); pywebview.api.weiter(); }
};
document.getElementById("k_spaeter").onclick = () => pywebview.api.spaeter();
document.getElementById("k_holen").onclick = () => {
  document.getElementById("k_holen").disabled = true;
  document.getElementById("fortschritt").hidden = false;
  document.getElementById("t_stand").hidden = false;
  document.getElementById("t_fehler").hidden = true;
  setzen("t_stand", SAETZE[sprache].m_laedt);
  /* ⚠️ DER KNOPF SAGT, WAS ER TUT. Waehrend des Ladens beendet «Spaeter»
     nicht bloss spaeter — er bricht einen laufenden Download ab, wartet
     auf das Aufraeumen und schliesst die Anwendung. Ein Knopf, dessen
     Aufschrift das verschweigt, ist eine Falle. */
  laeuft = true;
  malen();
  pywebview.api.holen();
};

/* Von Python gerufen. */
function fortschritt(promille, name) {
  document.querySelector("#fortschritt i").style.width = (promille / 10) + "%";
  setzen("t_stand", SAETZE[sprache].m_laedt + "  " + name + "  " +
                    Math.round(promille / 10) + " %");
}
/* ⚠️ DER FEHLER WIRD GEMERKT, nicht nur angezeigt. Wer die Sprache
   umstellt, waehrend eine Absage dasteht, soll sie uebersetzt sehen —
   sonst bleibt genau der Satz stehen, dessentwegen das Ganze gebaut
   wurde. `malen()` setzt ihn deshalb mit. `letzterFehler` steht oben,
   weil `let` nicht hochgezogen wird und `malen()` frueher laeuft. */
function fehlersatz() {
  if (!letzterFehler) return "";
  const vorlage = SAETZE[sprache][letzterFehler.schluessel];
  if (!vorlage) return letzterFehler.roh;      /* unbekannt: Rohtext */
  let satz = vorlage;
  for (const k of Object.keys(letzterFehler.werte)) {
    satz = satz.split("{" + k + "}").join(letzterFehler.werte[k]);
  }
  return satz;
}

function gescheitert(schluessel, werte, roh) {
  letzterFehler = { schluessel: schluessel, werte: werte || {}, roh: roh };
  document.getElementById("fortschritt").hidden = true;
  document.getElementById("t_stand").hidden = true;
  const f = document.getElementById("t_fehler");
  f.hidden = false;
  f.textContent = fehlersatz();
  document.getElementById("k_holen").disabled = false;
  laeuft = false;
  malen();
}
function fertig() { schritt("s_laden"); }

malen();
schritt("__SCHRITT__");
</script>
</body></html>"""


# Der Startbildschirm spricht vier Sprachen — die zuletzt gewaehlte.
#
# Er ist die einzige Stelle, die ihre Sprache nicht aus `app/static/js/`
# holen kann: er steht, bevor die Oberflaeche geladen ist. Deshalb liest er
# die Einstellung direkt. Die Saetze unten stehen in keiner anderen Datei.
#
# Benannte Schluessel statt eines Tupels: `test_app.py` prueft, dass alle
# vier Sprachen DIESELBEN Schluessel fuehren — so faellt ein Satz auf, der
# in einer Sprache fehlt.
START_SAETZE = {
    "de": {
        "unter": "Lokale Maskierung für Schweizer Dokumente",
        "laden": "Lokales KI-Modell wird geladen …",
        "erster": "Der erste Start dauert etwas länger.",
        "w_titel": "Willkommen",
        "w_text": "MASCHERA ersetzt Personendaten in einem Text durch "
                  "Platzhalter, damit Sie ihn einem KI-Werkzeug geben "
                  "kannst, ohne die Daten preiszugeben. Die Antwort setzt "
                  "MASCHERA anschliessend wieder zurück.",
        "w_sprache": "Sprache",
        "w_weiter": "Weiter",
        "m_titel": "Es fehlt noch das Sprach-Modell",
        "m_text": "Diese Version von MASCHERA benötigt noch das "
                  "eigentliche Sprach-Modell ({name}, {gb} GB) für die "
                  "lokale Verarbeitung auf diesem Gerät.",
        "m_quelle": "Quelle",
        "m_ziel": "Ziel",
        "m_danach": "Nach dem Download und der Qualitätsprüfung des "
                    "Modells läuft MASCHERA komplett offline bzw. lokal "
                    "auf diesem Gerät, also auch ohne Internet-Verbindung.",
        "m_kosten": "Es werden rund {gb} GB heruntergeladen. Mit Mobilfunk "
                    "und/oder Roaming entstehen womöglich echte "
                    "Zusatzkosten für die Datenübertragung.",
        "m_holen": "Jetzt herunterladen",
        "m_spaeter": "Später",
        "m_laedt": "Wird heruntergeladen und geprüft …",
        "m_ende": "Ohne Modell kein Betrieb. MASCHERA schliesst sich und "
                  "fragt beim nächsten Start wieder.",
        "m_f_abgebrochen":
            "Abgebrochen. Es liegt nichts Halbes auf der Platte.",
        "m_f_pruefsumme":
            "{datei}: die Prüfsumme stimmt nicht. Die Datei wurde verworfen. Was nicht stimmt, wird nicht geflickt.",
        "m_f_groesse":
            "{datei}: unerwartete Grösse. Verworfen.",
        "m_f_nicht_berechtigt":
            "Nicht berechtigt (HTTP {code}). Das heisst bei Hugging Face auch: es gibt das Repositorium noch nicht, oder es ist privat.",
        "m_f_nicht_gefunden":
            "Nicht gefunden (HTTP {code}). Die Adresse im Manifest stimmt nicht.",
        "m_f_nur_https":
            "Die Adresse im Manifest ist nicht https. Es wird nichts geholt.",
        "m_f_gegenstelle":
            "Die Gegenstelle hat ein Problem (HTTP {code}), nicht bei Ihnen. Bitte später nochmals versuchen.",
        "m_f_http":
            "Unerwartete Antwort (HTTP {code}).",
        "m_f_keine_verbindung":
            "Keine Verbindung. Netz prüfen und nochmals versuchen.",
        "m_f_nicht_schreibbar":
            "{datei} lässt sich nicht schreiben: Datenträger voll oder keine Schreibrechte?",
        "m_f_unvollstaendig":
            "Nach dem Holen fehlt etwas. Nichts wurde übernommen.",
        "m_abbrechen": "Abbrechen",
    },
    "fr": {
        "unter": "Masquage local pour documents suisses",
        "laden": "Chargement du modèle d’IA local …",
        "erster": "Le premier démarrage prend un peu plus de temps.",
        "w_titel": "Bienvenue",
        "w_text": "MASCHERA remplace les données personnelles d’un texte "
                  "par des marqueurs, pour que vous puissiez le confier à un "
                  "outil d’IA sans divulguer ces données. MASCHERA "
                  "rétablit ensuite les valeurs dans la réponse.",
        "w_sprache": "Langue",
        "w_weiter": "Continuer",
        "m_titel": "Le modèle linguistique manque encore",
        "m_text": "Cette version de MASCHERA a encore besoin du modèle "
                  "linguistique ({name}, {gb} Go) pour le traitement "
                  "local sur cet appareil.",
        "m_quelle": "Source",
        "m_ziel": "Destination",
        "m_danach": "Après le téléchargement et la vérification du "
                    "modèle, MASCHERA fonctionne entièrement en local sur "
                    "cet appareil, donc aussi sans connexion Internet.",
        "m_kosten": "Environ {gb} Go seront téléchargés. En itinérance ou "
                    "via le réseau mobile, cela peut entraîner de vrais "
                    "frais de transmission.",
        "m_holen": "Télécharger maintenant",
        "m_spaeter": "Plus tard",
        "m_laedt": "Téléchargement et vérification …",
        "m_ende": "Pas de modèle, pas de fonctionnement. MASCHERA se "
                  "ferme et redemandera au prochain démarrage.",
        "m_f_abgebrochen":
            "Interrompu. Rien d’incomplet ne reste sur le disque.",
        "m_f_pruefsumme":
            "{datei} : la somme de contrôle ne correspond pas. Le fichier a été rejeté. Ce qui ne correspond pas n’est pas rafistolé.",
        "m_f_groesse":
            "{datei} : taille inattendue. Rejeté.",
        "m_f_nicht_berechtigt":
            "Non autorisé (HTTP {code}). Chez Hugging Face cela signifie aussi : le dépôt n’existe pas encore, ou il est privé.",
        "m_f_nicht_gefunden":
            "Introuvable (HTTP {code}). L’adresse du manifeste est fausse.",
        "m_f_nur_https":
            "L’adresse du manifeste n’est pas en https. Rien n’est téléchargé.",
        "m_f_gegenstelle":
            "Le serveur distant a un problème (HTTP {code}), pas vous. Réessayez plus tard.",
        "m_f_http":
            "Réponse inattendue (HTTP {code}).",
        "m_f_keine_verbindung":
            "Pas de connexion. Vérifiez le réseau et réessayez.",
        "m_f_nicht_schreibbar":
            "Impossible d’écrire {datei} : disque plein ou pas de droits d’écriture ?",
        "m_f_unvollstaendig":
            "Après le téléchargement il manque quelque chose. Rien n’a été repris.",
        "m_abbrechen": "Annuler",
    },
    "it": {
        "unter": "Mascheratura locale per documenti svizzeri",
        "laden": "Caricamento del modello IA locale …",
        "erster": "Il primo avvio richiede un po’ più di tempo.",
        "w_titel": "Benvenuto",
        "w_text": "MASCHERA sostituisce i dati personali di un testo con "
                  "segnaposto, così si può darlo a uno strumento di IA "
                  "senza rivelarli. Poi MASCHERA ripristina i valori "
                  "nella risposta.",
        "w_sprache": "Lingua",
        "w_weiter": "Avanti",
        "m_titel": "Manca ancora il modello linguistico",
        "m_text": "Questa versione di MASCHERA ha ancora bisogno del "
                  "modello linguistico ({name}, {gb} GB) per "
                  "l’elaborazione locale su questo dispositivo.",
        "m_quelle": "Fonte",
        "m_ziel": "Destinazione",
        "m_danach": "Dopo il download e la verifica del modello, MASCHERA "
                    "funziona completamente in locale su questo "
                    "dispositivo, quindi anche senza connessione a "
                    "Internet.",
        "m_kosten": "Verranno scaricati circa {gb} GB. Con rete mobile "
                    "e/o roaming possono sorgere costi di trasmissione "
                    "reali.",
        "m_holen": "Scaricare ora",
        "m_spaeter": "Più tardi",
        "m_laedt": "Download e verifica in corso …",
        "m_ende": "Senza modello non si lavora. MASCHERA si chiude e "
                  "chiederà di nuovo al prossimo avvio.",
        "m_f_abgebrochen":
            "Interrotto. Sul disco non resta nulla di incompleto.",
        "m_f_pruefsumme":
            "{datei}: la somma di controllo non corrisponde. Il file è stato scartato. Ciò che non torna non si aggiusta.",
        "m_f_groesse":
            "{datei}: dimensione inattesa. Scartato.",
        "m_f_nicht_berechtigt":
            "Non autorizzato (HTTP {code}). Su Hugging Face significa anche: il repository non esiste ancora, oppure è privato.",
        "m_f_nicht_gefunden":
            "Non trovato (HTTP {code}). L’indirizzo nel manifesto non è corretto.",
        "m_f_nur_https":
            "L’indirizzo nel manifesto non è https. Non viene scaricato nulla.",
        "m_f_gegenstelle":
            "Il server remoto ha un problema (HTTP {code}), non questo dispositivo. Riprovare più tardi.",
        "m_f_http":
            "Risposta inattesa (HTTP {code}).",
        "m_f_keine_verbindung":
            "Nessuna connessione. Controllare la rete e riprovare.",
        "m_f_nicht_schreibbar":
            "Impossibile scrivere {datei}: disco pieno o mancano i permessi di scrittura?",
        "m_f_unvollstaendig":
            "Dopo il download manca qualcosa. Non è stato preso nulla.",
        "m_abbrechen": "Annullare",
    },
    "en": {
        "unter": "Local masking for Swiss documents",
        "laden": "Loading local AI model …",
        "erster": "The first start takes a little longer.",
        "w_titel": "Welcome",
        "w_text": "MASCHERA replaces personal data in a text with "
                  "placeholders, so you can hand it to an AI tool without "
                  "giving the data away. MASCHERA then puts the real "
                  "values back into the answer.",
        "w_sprache": "Language",
        "w_weiter": "Continue",
        "m_titel": "The language model is still missing",
        "m_text": "This version of MASCHERA still needs the language "
                  "model ({name}, {gb} GB) for local processing on this "
                  "device.",
        "m_quelle": "Source",
        "m_ziel": "Target",
        "m_danach": "After the download and the integrity check, MASCHERA "
                    "runs completely locally on this device, also "
                    "without an internet connection.",
        "m_kosten": "About {gb} GB will be downloaded. On mobile data "
                    "and/or roaming this can cause real transfer costs.",
        "m_holen": "Download now",
        "m_spaeter": "Later",
        "m_laedt": "Downloading and verifying …",
        "m_ende": "No model, no operation. MASCHERA closes and will ask "
                  "again on the next start.",
        "m_f_abgebrochen":
            "Cancelled. Nothing half-finished is left on disk.",
        "m_f_pruefsumme":
            "{datei}: the checksum does not match. The file was discarded. What does not match is not patched up.",
        "m_f_groesse":
            "{datei}: unexpected size. Discarded.",
        "m_f_nicht_berechtigt":
            "Not authorised (HTTP {code}). On Hugging Face this also means: the repository does not exist yet, or it is private.",
        "m_f_nicht_gefunden":
            "Not found (HTTP {code}). The address in the manifest is wrong.",
        "m_f_nur_https":
            "The address in the manifest is not https. Nothing is downloaded.",
        "m_f_gegenstelle":
            "The remote side has a problem (HTTP {code}), not you. Try again later.",
        "m_f_http":
            "Unexpected response (HTTP {code}).",
        "m_f_keine_verbindung":
            "No connection. Check the network and try again.",
        "m_f_nicht_schreibbar":
            "Cannot write {datei}: disk full or no write permission?",
        "m_f_unvollstaendig":
            "Something is missing after the download. Nothing was taken over.",
        "m_abbrechen": "Cancel",
    },
}


def start_sprache() -> str:
    """Die zuletzt gewaehlte Sprache — oder Deutsch.

    Faellt nie mit einem Fehler aus: der Startbildschirm ist das Erste, was
    der Anwender sieht, und eine kaputte Einstellungsdatei darf ihn nicht
    verhindern. Auch der Import selbst koennte auf einer halben Umgebung
    scheitern.
    """
    try:
        from core import einstellungen
        return einstellungen.lade().get("sprache", "de")
    except Exception:  # noqa: BLE001, die Startseite kommt auch ohne lesbare Einstellungen
        return "de"


def startseite(schritt: str = "s_laden", modell: dict[str, Any] | None = None) -> str:
    """Die Startseite mit der echten Maske und der echten Fassung.

    `schritt` waehlt, was zu sehen ist — `s_laden` ist der gewoehnliche
    Start, `s_willkommen` das Onboarding. `modell` traegt Name, Groesse,
    Quelle und Ziel, wenn die Gewichte fehlen.

    Alle vier Sprachen gehen mit in die Seite, damit der Schalter ohne
    Neuladen wechselt — ein Neuladen verloere Schritt und Fortschritt.
    """
    maske = ""
    try:
        roh = (Path(__file__).resolve().parent / "static" / "maske.svg"
               ).read_text(encoding="utf-8")
        # Nur das <svg>-Element, ohne die Kommentare davor.
        i = roh.find("<svg")
        if i >= 0:
            maske = roh[i:]
    except OSError:
        pass
    spr = start_sprache()
    saetze = START_SAETZE.get(spr, START_SAETZE["de"])
    # Die ausdrueckliche Farbwahl gilt auch hier. Sonst folgte der
    # Startbildschirm dem System, waehrend die Oberflaeche dahinter die Wahl
    # des Anwenders traegt, und es gaebe einen hellen Blitz. Dieselbe
    # Ueberlegung wie in der Wurzelroute in `app/oberflaeche.py`.
    try:
        from core import einstellungen as _e
        thema = _e.lade().get("thema", "automatisch")
    except Exception:  # noqa: BLE001
        thema = "automatisch"
    kopf = f' data-thema="{thema}"' if thema in ("hell", "dunkel") else ""

    # ⚠️ Ueber `json.dumps` und nicht von Hand zusammengesetzt. Die Saetze
    # tragen Anfuehrungszeichen, Apostrophe und Zeilenumbrueche in vier
    # Sprachen; eine selbstgebaute Maskierung waere die Stelle, an der
    # eines Tages ein franzoesisches «l’outil» die Seite zerlegt.
    orte = modell or {"fehlt": False, "name": "", "gb": "",
                      "quelle": "", "quelle_kurz": "",
                      "ziel": "", "ziel_kurz": ""}
    return (STARTSEITE.replace("__THEMA__", kopf)
                      .replace("__MASKE__", maske)
                      .replace("__SATZ__", saetze["unter"])
                      .replace("__LADEN__", saetze["laden"])
                      .replace("__ERSTER__", saetze["erster"])
                      .replace("__FASSUNG__", fassung_lesen())
                      .replace("__SAETZE__", json.dumps(START_SAETZE,
                                                        ensure_ascii=False))
                      # `</` maskiert: ein Pfad mit `</script>` schloesse
                      # sonst das Skript (Gegenpruefung 28.11.2026).
                      .replace("__ORTE__", json.dumps(orte, ensure_ascii=False)
                               .replace("</", "<\\/"))
                      .replace("__SPRACHE__", spr)
                      .replace("__SCHRITT__", schritt))


def berechtigungen_richten() -> str:
    """Die kaputte Methode in pywebview ersetzen. Gibt zurueck, was geschah.

    `tests/test_fenster.py` Punkt 15 ruft sie auf — ohne Fenster, ohne
    Anzeige.
    """
    from webview.platforms import qt as schicht
    from qtpy.QtWebEngineCore import QWebEnginePage as Seite

    seite = getattr(schicht.BrowserView, "WebPage", None)
    if seite is None or not hasattr(seite, "onFeaturePermissionRequested"):
        # Kein WebEngine — dann gibt es die Methode nicht und auch den
        # Fehler nicht. Nicht still hinnehmen: der Bau soll es sagen.
        return "keine WebEngine-Schicht, nichts zu richten"

    erlaubt = {getattr(Seite.Feature, n) for n in ERLAUBT
               if hasattr(Seite.Feature, n)}
    ja = Seite.PermissionPolicy.PermissionGrantedByUser
    nein = Seite.PermissionPolicy.PermissionDeniedByUser

    def onFeaturePermissionRequested(self: Any, url: Any, merkmal: Any) -> None:
        self.setFeaturePermission(url, merkmal,
                                  ja if merkmal in erlaubt else nein)

    seite.onFeaturePermissionRequested = onFeaturePermissionRequested
    return f"{len(erlaubt)} Merkmal(e) erlaubt, alles andere verweigert"


# Herunterladen im eigenen Fenster.
#
# pywebview ruft beim Herunterladen eine Qt5-Schnittstelle auf, die es in
# Qt6 nicht mehr gibt:
#
#     webview/platforms/qt.py, on_download_requested:
#         download.setPath(path)
#     QWebEngineDownloadRequest.setPath  ->  gibt es nicht
#     setDownloadDirectory / setDownloadFileName  ->  gibt es
#
# Zwei weitere Maengel derselben Methode:
#
#   * Der Namensvorschlag kaeme aus `download.url().path()`. Die
#     Oberflaeche laedt ueber einen `blob:`-Verweis herunter, und dessen
#     Pfad ist eine nackte UUID. Der richtige Name steht in
#     `downloadFileName()` — Qt fuellt ihn aus dem `download`-Merkmal des
#     Verweises, und genau das setzt `app/static/js/`.
#   * Wer den Dialog abbricht, liesse die Anfrage haengen. Ohne `cancel()`
#     wartet Qt auf eine Entscheidung, die nie kommt.
#
# NICHTS WIRD OHNE DIALOG GESCHRIEBEN. Ein Werkzeug, das damit wirbt,
# nichts abzulegen, darf nicht von sich aus in einen Ordner schreiben —
# auch nicht in den Downloadordner.
SPEICHERN_UNTER = {
    "de": "Speichern unter",
    "fr": "Enregistrer sous",
    "it": "Salva con nome",
    "en": "Save as",
}


def downloads_richten() -> str:
    """Die kaputte Methode in pywebview ersetzen. Gibt zurueck, was geschah.

    `tests/test_fenster.py` ruft sie auf — ohne Fenster, ohne Anzeige.
    """
    from webview.platforms import qt as schicht

    sicht = getattr(schicht, "BrowserView", None)
    if sicht is None or not hasattr(sicht, "on_download_requested"):
        return "keine WebEngine-Schicht, nichts zu richten"

    def on_download_requested(self: Any, anfrage: Any) -> None:
        # Erst hier importieren und nicht weiter oben: ein Import beim Richten
        # bindet die Klasse fest ins Abschlussobjekt, und dann laesst sie sich
        # nicht mehr ersetzen. `test_fenster.py` Punkt 16 baut den Dialog nach, um
        # ohne Anzeige zu pruefen, und bekaeme sonst den echten — der braucht eine
        # QApplication und bricht den Lauf ab.
        from qtpy.QtWidgets import QFileDialog

        name = ""
        try:
            name = anfrage.downloadFileName() or ""
        except Exception:  # noqa: BLE001, S110 (kein Name vorgeschlagen, der Dialog fragt ohnehin)
            pass
        if not name:
            name = "maschera"

        titel = SPEICHERN_UNTER.get(start_sprache(), SPEICHERN_UNTER["de"])
        ziel, _ = QFileDialog.getSaveFileName(
            self, titel, str(Path.home() / name))
        if not ziel:
            # ⚠️ Abgebrochen heisst ABGEBROCHEN, nicht «wartet weiter».
            anfrage.cancel()
            return
        p = Path(ziel)
        anfrage.setDownloadDirectory(str(p.parent))
        anfrage.setDownloadFileName(p.name)
        anfrage.accept()

    sicht.on_download_requested = on_download_requested
    return "Ziel ueber Verzeichnis und Name statt setPath()"


def startfehler_html(e: BaseException) -> str:
    """Die Fehlerseite im Fenster, wenn der Dienst nicht startet."""
    import html
    return (
        "<!doctype html><html><head><meta http-equiv='Content-Security-Policy' "
        "content=\"default-src 'none'; style-src 'unsafe-inline'\"></head>"
        "<body style='font-family:system-ui;padding:2rem;line-height:1.5'>"
        "<h2>MASCHERA konnte nicht starten</h2>"
        f"<p><b>{html.escape(type(e).__name__)}</b></p>"
        "<pre style='white-space:pre-wrap'>"
        f"{html.escape(str(e))}</pre></body></html>")
