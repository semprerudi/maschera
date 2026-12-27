/* HILFE UND IMPRESSUM — EINE QUELLE.
 *
 * Eine eigene Datei aus zwei Gruenden:
 *
 * 1. Der Text soll an einer Stelle gepflegt werden. Jede Kopie driftet,
 *    sobald jemand den Hilfetext korrigiert.
 *
 * 2. Das Impressum traegt den Namen des Entwicklers, und
 *    die Veroeffentlichungswache weist Personennamen zurueck. Die Ausnahme
 *    dafuer schluesselt auf (Datei, gefundener Text) — in `app/static/js/`
 *    waere sie fuer Tausende Zeilen gueltig und die Wache dort blind. Hier
 *    traegt sie eine kleine Datei mit genau diesem Zweck.
 *
 * `js/menue.js` importiert sie. Der Inhalt liegt an `globalThis`, damit die
 * Werkzeuge ihn unter node ohne Browser lesen (`tools/specs_bauen.py`).
 *
 * Der Aufbau ist Daten und kein HTML: `["h", …]`, `["p", …]`,
 * `["ul", […]]`, `["tab", [[links, rechts], …]]`, seit 3.0.0 auch
 * `["inhalt"]` (Inhaltsverzeichnis), `["zwei", [[titel, text], …]]` (zwei Karten
 * mit Muster) und `["merke", …]` (der Satz, den niemand ueberlesen soll), seit 3.1.0
 * `["skizze"]` (die bewegte Systemskizze, gebaut mit `tools/systemskizze.py`). Gebaut wird daraus mit
 * `document.createElement` — `innerHTML` kommt nicht vor.
 *
 * FETT IST EIN STUECK, KEIN ZEICHEN IM TEXT. Statt einer Zeichenkette darf
 * der Inhalt eine LISTE aus Stuecken sein; ein Stueck ist entweder eine
 * Zeichenkette oder `["b", "…"]`. Eine Auszeichnung IM Text (`**so**`)
 * haette einen Zerleger gebraucht, und der naechste Schritt waere
 * `innerHTML` gewesen.
 */
const HILFE_DE = [
  ["inhalt"],

  ["h", "Was MASCHERA macht"],
  ["p", "MASCHERA ersetzt Personendaten durch Platzhalter, damit Sie "
      + "einen Text oder ein Dokument einem KI-Werkzeug geben können, "
      + "ohne die Daten preiszugeben. Aus «Andrea Brülhart» wird "
      + "«[FULLNAME_1]». Die Antwort der KI setzt MASCHERA "
      + "anschliessend wieder zurück. Alles läuft auf Ihrem Gerät."],
  ["skizze"],

  ["h", "Der Weg durch das Fenster"],
  ["p", ["Das Fenster hat zwei Ansichten. Oben in der Mitte wechseln Sie "
        + "zwischen ",
       ["b", "1 Maskieren"],
       " und ",
       ["b", "2 Mit KI weiterarbeiten"],
       ". Der Schritt, in dem Sie sind, hat einen dunklen Kreis, ein "
        + "erledigter einen grünen Haken."]],
  ["ul", [
    [["b", "Maskieren"],
     ": links der Originaltext, rechts der maskierte Text "
      + "und dem Vokabular in einem Kasten. Darunter lädt der Knopf mit dem "
      + "Dateiformat das Dokument maskiert herunter, sein Pfeil wählt das "
      + "Format. Oft ist die Arbeit damit fertig."],
    [["b", "In Prompt übernehmen"],
     " unter dem Kasten nimmt den maskierten Text mit und wechselt zur "
      + "zweiten Ansicht."],
    [["b", "Mit KI weiterarbeiten"],
     ": Promptzusammenführung, Antwort und Finaler Text nebeneinander. Zurück "
      + "geht es mit dem Umschalter oben, die Arbeit bleibt erhalten."],
    [["b", "Neu"],
     " oben links leert alles und beginnt von vorn; am Ende der KI-Ansicht "
      + "heisst derselbe Knopf «Neu beginnen»."],
    "Im schmalen Fenster stehen die Kästen untereinander, «Text» und "
      + "«Vokabular» sind dort zwei Reiter.",
  ]],
  ["tab", [
    ["Originaltext",
     ["Text einfügen, tippen oder eine oder mehrere Dateien "
       + "hineinziehen: Word, Excel, PowerPoint, OpenDocument, PDF, "
       + "Bilder, Mails, Webseiten und Textdateien. Die ganze Liste "
       + "steht unten bei «Welche Dateien gehen, hin und zurück». Dann ",
       ["b", "Maskieren"],
       ". Höchstens {mb} MB je Datei; die Dauer hängt an der "
        + "Textlänge und nicht an der Dateigrösse. Rund 100 Seiten (300 "
        + "000 Zeichen) brauchen etwa eine Minute. Gescannte Seiten und "
        + "Bilder brauchen länger, weil MASCHERA sie zuerst lesen muss."]],
    ["Maskierter Text",
     ["Das Ergebnis. Jeder Platzhalter ist farbig; ein Rechtsklick "
        + "darauf ändert oder entfernt ihn, ein Rechtsklick auf "
        + "gewöhnlichen Text maskiert ihn nachträglich. ",
       ["b", "Bearbeiten"],
       " öffnet den Text zum Korrigieren von Hand; die Platzhalter "
        + "dabei stehen lassen. Bei einer Datei lädt der Knopf unter "
        + "dem Kasten sie maskiert herunter. Im schmalen Fenster sind «Text» und "
        + "«Vokabular» zwei Reiter."]],
    ["Promptzusammenführung",
     ["Ihre Frage an das KI-Werkzeug. Darunter zeigt der Kasten «Prompt & "
        + "maskierter Text», was wirklich hinausgeht. ",
       ["b", "Alles kopieren und … öffnen"],
       " legt beides in die Zwischenablage und öffnet den gewählten "
        + "Dienst. Mit dem Einfügen dort verlässt der Text Ihr Gerät."]],
  ]],
  ["rot", "Ab hier arbeiten Sie selbst online. Nehmen Sie den Prompt zum "
      + "KI-Dienst, arbeiten Sie dort, bis das Ergebnis stimmt, und "
      + "kommen Sie mit der Antwort hierher zurück."],
  ["tab", [
    ["Antwort",
     "Die Antwort des Dienstes hier einfügen."],
    ["Bearbeitete Datei",
     ["Hat die KI eine ganze Datei bearbeitet (Word, PowerPoint, Excel, OpenDocument oder Text)? ",
       ["b", "Datei"],
       " unter der Antwort setzt die echten Daten darin ein und lädt sie herunter."]],
    ["Finaler Text",
     [["b", "Vokabular einpflegen"],
       " setzt Ihre echten Daten wieder ein, über das Wörterbuch."]],
  ]],

  ["h", "Welche Dateien gehen, hin und zurück"],
  ["tab", [
    ["Word, Excel, PowerPoint, OpenDocument, auch als Vorlage",
     "Im selben Format. Mit echten Daten zurück: ja."
      + " Endungen: docx, dotx, xlsx, xlsm, xltx, xltm, pptx, potx, "
      + "odt, ods, odp, ott, ots, otp."],
    ["Text, HTML, CSV, JSON, XML, Markdown, YAML, Untertitel und andere Textdateien",
     "Im selben Format. Mit echten Daten zurück: ja."
      + " Endungen: txt, md, csv, json, tsv, html, htm, xml, yaml, "
      + "yml, ini, sql, log, tex, rst, adoc, srt, vtt."],
    ["Mails, RTF, Kalender, Kontakte",
     "Als Text (.txt). Mit echten Daten zurück: ja, als Text."
      + " Endungen: eml, msg, mbox, rtf, ics, vcf."],
    ["PDF, auch gescannt",
     "Als geschwärztes PDF. Mit echten Daten zurück: nein. Endungen: pdf."],
    ["Bilder: JPG, PNG, TIFF, WebP, AVIF, HEIC",
     "Als geschwärztes Bild, mehrseitige TIFF als PDF. Mit echten "
      + "Daten zurück: nein."
      + " Endungen: png, jpg, jpeg, bmp, tif, tiff, gif. WebP, AVIF "
      + "und HEIC wandelt der Browser vorher um, wenn er sie kennt."],
  ]],
  ["p", [["b", "Mehrere Dateien auf einmal"]]],
  ["ul", [
    "Legen Sie bis zu 30 Dateien zusammen ab, auch verschiedene "
      + "Arten, und maskieren Sie einmal. Dieselbe Person bekommt in "
      + "allen Dateien denselben Platzhalter.",
    "Danach lädt der Knopf «5 Dateien mit Tags» (auf dem Handy «ZIP"
      + " mit Tags») alle maskiert in einem ZIP herunter, jede in ihrem"
      + " Format.",
    "Hat die KI sie bearbeitet, entpacken Sie das ZIP und wählen "
      + "unter der Antwort mit «Datei» alle zusammen. Zurück kommt ein "
      + "ZIP mit den echten Daten.",
    "Lässt sich eine Datei nicht maskieren, nennt MASCHERA sie mit "
      + "dem Grund. Die anderen kommen trotzdem.",
    "In den Prompt kommen alle Dateien als ein Text. Ändern Sie den"
      + " Originaltext von Hand, gibt es nur noch den Text und kein "
      + "ZIP.",
  ]],
  ["p", [["b", "Was nicht geht"]]],
  ["ul", [
    "Die alten Formate DOC, XLS und PPT: bitte zuerst als .docx,"
      + " .xlsx oder .pptx speichern.",
    "Office-Dateien mit Passwort. Bei einem PDF mit Passwort fragt "
      + "MASCHERA danach.",
    "Fertige ZIP-Dateien: bitte zuerst entpacken.",
    "HEIC-Fotos in Browsern, die das Format nicht kennen: als JPG "
      + "speichern.",
  ]],

  ["h", "Was mit Ihrer Datei passiert"],
  ["p", ["Für die KI nehmen Sie den maskierten Text. Brauchen "
        + "Sie das Dokument selbst, lädt der Knopf links von ",
       ["b", "In Prompt übernehmen"],
       " es maskiert herunter, im selben Format. Jeder Wert aus dem "
        + "Wörterbuch wird dabei in der ganzen Datei ersetzt, auch an "
        + "Stellen, die der Originaltext nicht zeigt."]],
  ["tab", [
    ["Word",
     "Formatierung, Tabellen und Fettschrift bleiben. Jeder "
      + "Platzhalter steht schwarz hinterlegt mit weisser Schrift. "
      + "Mitmaskiert werden Kopf- und Fusszeilen, Fussnoten, "
      + "Kommentare, Textfelder, gelöschter Text der "
      + "Änderungsverfolgung, Link-Adressen und Bildbeschreibungen. "
      + "Was Sie im maskierten Text von Hand ändern, gilt auch in der Datei. Autor, "
      + "Firma, die Namen bei Kommentaren und das Vorschaubild werden "
      + "entfernt."],
    ["PDF",
     "Jeder Wert bekommt einen schwarzen Balken, der Platzhalter "
      + "steht weiss darauf. Der Wert wird aus der Seite entfernt, "
      + "nicht nur verdeckt. Gescannte Seiten und Bilder im PDF liest "
      + "MASCHERA mit Texterkennung und schwärzt sie ebenso. Angaben, "
      + "Lesezeichen, Notizen, Links, Formularfelder und Anhänge "
      + "werden entfernt. Ein Archiv-PDF (PDF/A) bleibt eines."],
    ["Scans und Fotos",
     "Die Texterkennung liest sie auch schräg, quer oder auf dem "
      + "Kopf, blass gedruckt oder im Schatten fotografiert, dazu "
      + "Tabellen mit Linien und Formulare mit einem Kästchen je "
      + "Buchstabe. Sie kann sich verlesen: Bitte prüfen Sie das "
      + "Ergebnis."],
    ["Bilder",
     "PNG, JPEG, WebP, BMP, TIFF und GIF liest MASCHERA mit Texterkennung "
      + "und schwärzt den Text darin. Das Bild behält seine Grösse; "
      + "Angaben der Kamera wie Ort und Zeit fallen weg. PNG und JPEG "
      + "behalten ihr Format, die anderen kommen als PNG."],
    ["PowerPoint, Excel, OpenDocument",
     "Die Formatierung bleibt. In PowerPoint und OpenDocument ist "
      + "jeder Platzhalter schwarz hinterlegt; Excel-Zellen lassen "
      + "sich so nicht hervorheben. Mitmaskiert werden Folienmaster "
      + "und Layouts, Kopf- und Fusszeilen, Kommentare, Links, Notizen, "
      + "Bildbeschreibungen, Auswahllisten und Diagramme, und Text in "
      + "Bildern wird geschwärzt. Was neben dem Inhalt steht, etwa ein "
      + "Kommentar, finden Sie am Ende des Originaltexts. Ein "
      + "Blatt, das nach einer Person heisst, wird samt Verweisen "
      + "umbenannt. Eine Vorlage kommt als Vorlage zurück."],
    ["Mail und Text",
     "Textdateien, HTML, CSV und JSON kommen im selben Format "
      + "zurück, Mails, RTF, Kalender und Kontakte als Text. Den "
      + "maskierten Text können Sie auch kopieren."],
  ]],
  ["p", "Fotos, Gesichter und Unterschriften erkennt MASCHERA nicht. "
      + "Sie bleiben in der Datei, und beim Lesen steht ein Hinweis da."],
  ["p", "Zum Schluss liest MASCHERA die fertige Datei nochmals, "
      + "unabhängig vom Maskieren. Steht noch ein Wert darin, bekommen "
      + "Sie die Datei trotzdem, und ein Hinweis nennt den Platzhalter "
      + "und wo er steht, nie den Wert. Prüfen Sie die Datei dann "
      + "selbst und schwärzen Sie fertig."],
  ["p", "Die Datei heisst wie das Original, mit «_masc_and_tags» oder "
      + "«_black_no_tags» hinten. Steht darin ein verdeckter Name, "
      + "sagt es ein Hinweis. Benennen Sie die Datei dann vor dem Weitergeben um."],

  ["h", "Mit Tags oder geschwärzt"],
  ["p", "Der Pfeil am Knopf zum Herunterladen bietet zwei Fassungen. "
      + "MASCHERA merkt sich Ihre Wahl."],
  ["zwei", [
    ["Mit Tags",
     "Der Platzhalter steht im schwarzen Block, etwa [FULLNAME_1]. "
      + "Gedacht für die Arbeit mit einer KI: deren Antwort lässt sich "
      + "über das Wörterbuch zurückwandeln."],
    ["Geschwärzt",
     "Statt des Platzhalters steht ein schwarzer Block, für jeden "
      + "Wert gleich lang; im PDF und im Bild ein leerer Balken. "
      + "Gedacht zum Weitergeben an Menschen. Diese Datei lässt sich "
      + "nicht mehr zurückwandeln."],
  ]],

  ["h", "Die Platzhalter"],
  ["p", "Ein Platzhalter nennt die Art des Werts und eine Nummer: "
      + "[FULLNAME_1], [DATE_2], [IBAN_1]. Derselbe Wert bekommt im "
      + "ganzen Text dieselbe Nummer. So sieht auch die KI, dass "
      + "zweimal dieselbe Person gemeint ist."],
  ["tab", [
    ["Person",
     "Name, Vorname, Beruf, Rolle in der Familie, Alter, "
      + "Geschlecht, Zivilstand"],
    ["Herkunft und Zugehörigkeit",
     "Nationalität, Religion, Heimatort, Aufenthaltsstatus, "
      + "Bewilligung, Stimmrecht, Land"],
    ["Anschrift und Ort",
     "Strasse, Hausnummer, Postleitzahl, Ort, Gebäude- und "
      + "Wohnungsnummer (EGID, EWID), Parzelle"],
    ["Erreichbarkeit",
     "E-Mail, Telefon, Webadresse, IP-Adresse, Benutzername"],
    ["Amtliche Nummern",
     "AHV-Nummer, UID, Ausweisnummer, Gemeindenummer, Autonummer"],
    ["Finanzen",
     "IBAN, Kreditkarte, QR-Referenz, Betrag"],
    ["Gesundheit und Versicherung",
     "Versichertenkarte, Patientennummer, Sozialversicherung, "
      + "Police, Gesundheitseinrichtung, ZSR, GLN"],
    ["Verfahren, Zeit, Organisation",
     "Dossier- und Fallnummer, Datum, Uhrzeit, Organisation"],
  ]],
  ["p", ["Kantone werden erkannt, aber nie ersetzt. Unter ",
       ["b", "Einstellungen"],
       " sehen Sie alle Arten und schalten einzelne aus. Im Text "
        + "ändert ein Rechtsklick auf einen Platzhalter seine Art oder "
        + "entfernt ihn."]],

  ["h", "Das Wörterbuch"],
  ["p", ["Es hält fest, welcher Platzhalter für welchen Wert steht, und "
        + "liegt nur im Browserfenster. Im ",
       ["b", "Vokabular"],
       " sehen Sie jeden Platzhalter mit seinem Wert, korrigieren "
        + "einen Wert oder entfernen eine Maske. Wer das Wörterbuch "
        + "verliert, kann den Text nie mehr zurückwandeln. Deshalb der "
        + "Knopf ",
       ["b", "Herunterladen"],
       ". Die Datei enthält die echten Werte. Mit einem Passwort wird "
        + "sie verschlüsselt (AES-256), beim Hochladen fragt MASCHERA "
        + "danach. Ohne das Passwort lässt sie sich nie mehr öffnen. "
        + "Ohne Schutz gesichert, gehört sie an einen Ort, an den auch "
        + "das Original gehört."]],

  ["h", "Grenzen: bitte selbst nachsehen"],
  ["merke", ["Das Modell kann Personendaten ",
       ["b", "übersehen"],
       ". Sehen Sie sich den maskierten Text an, ",
       ["b", "bevor"],
       " Sie ihn hinausgeben. Das ist der einzige Handgriff, den "
        + "Ihnen kein Werkzeug abnimmt."]],
  ["p", "MASCHERA maskiert im Zweifel zu viel. Ein Ortsname, der wie "
      + "ein Nachname aussieht, wird ersetzt. Das ist Absicht: ein zu "
      + "viel ersetztes Wort kostet Sie einen Handgriff, ein "
      + "übersehenes kostet die Daten einer Person."],
  ["p", "Umgekehrt ist ein leerer Befund keine Entwarnung. Ein Bild "
      + "oder eine Scanseite ohne lesbaren Text wird abgewiesen statt "
      + "«sauber» gemeldet. Dort ist nichts zu erkennen, nicht nichts "
      + "zu finden."],

  ["h", "Eigene Regeln"],
  ["p", ["Dossiernummern, Fallnummern, interne Projektnamen: was nur "
        + "bei Ihnen vorkommt, kennt kein Modell. Unter ",
       ["b", "Einstellungen → Eigene Regeln"],
       " tragen Sie es als YAML ein. Die Schlüssel sind englisch, "
        + "damit dieselbe Datei in jeder Bediensprache funktioniert; die "
        + "Werte bleiben in der Sprache Ihrer Dokumente. Mit dem "
        + "Schalter darunter setzen Sie die Regeln aus, ohne sie zu "
        + "löschen."]],

  ["h", "Warum nichts hinausgeht"],
  ["p", "Die Erkennung läuft vollständig auf diesem Gerät. Im Betrieb "
      + "wird nichts nachgeladen und nichts gesendet, auch keine "
      + "Schriften, keine Symbole und keine Statistik. Ohne "
      + "Netzverbindung funktioniert alles ausser dem Öffnen des "
      + "KI-Dienstes."],
  ["p", "Eine Ausnahme wählen Sie selbst: «Nach Updates suchen» im "
      + "Menü fragt GitHub einmal nach der neuesten Fassungsnummer. "
      + "Mitgeschickt wird nichts, und ohne diesen Klick fragt "
      + "MASCHERA nie."],
  ["p", "Je nach Paket liegt das Modell schon darin, oder es wird "
      + "einmal beim ersten Start geholt: aus einer benannten Quelle, "
      + "mit Prüfsumme, und erst nachdem Sie zugestimmt haben. Sie "
      + "können auch ablehnen und es später tun. Reisst die Verbindung "
      + "ab, lädt MASCHERA an derselben Stelle weiter. Danach ist es "
      + "hier und bleibt hier."],
  ["p", ["Es gibt in MASCHERA keinen Endpunkt, der Text verschickt, und "
        + "es wird auch keinen geben. Der Weg nach draussen führt immer "
        + "über Ihre Zwischenablage: Sie kopieren, Sie fügen ein. Damit "
        + "bleibt sichtbar, was hinausgeht. Der Kasten ",
       ["b", "Prompt & maskierter Text"],
       " zeigt genau den Text, der zum Dienst gelangt."]],
  ["p", "Geschrieben wird nur, was Sie ausdrücklich speichern: Ihre "
      + "Regeln, Vorlagen, Vorlieben und Einstellungen. Kein "
      + "Dokumentinhalt, kein Wörterbuch, kein Protokoll."],

  ["h", "Pseudonymisierung, nicht Anonymisierung"],
  ["p", ["Über das Wörterbuch ist jede Maskierung umkehrbar, und genau "
        + "das macht das Werkzeug brauchbar. Deshalb heisst der Knopf ",
       ["b", "Maskieren"],
       ". Ein maskierter Text ist kein anonymer Text: solange das "
        + "Wörterbuch existiert, ist der Bezug zur Person herstellbar."]],
  ["p", ["Das Werkzeug ist offene Software. Wer einen Fehler findet "
        + "oder etwas beitragen möchte: der Quelltext steht im Menü "
        + "unter ",
       ["b", "Quellcode auf GitHub"],
       "."]],
];

const HILFE_FR = [
  ["inhalt"],

  ["h", "Ce que fait MASCHERA"],
  ["p", "MASCHERA remplace les données personnelles par des marqueurs, "
      + "pour que vous puissiez confier un texte ou un document à un "
      + "outil IA sans livrer ces données. « Andrea Brülhart » devient "
      + "« [FULLNAME_1] ». MASCHERA rétablit ensuite la réponse de "
      + "l’IA. Tout se passe sur votre appareil."],
  ["skizze"],

  ["h", "Le parcours dans la fenêtre"],
  ["p", ["La fenêtre a deux vues. En haut au centre, vous passez de ",
       ["b", "1 Masquer"],
       " à ",
       ["b", "2 Continuer avec l’IA"],
       " et inversement. L’étape où vous êtes porte un cercle foncé, une "
        + "étape terminée une coche verte."]],
  ["ul", [
    [["b", "Masquer"],
     " : à gauche le texte original, à droite le texte "
      + "masqué et le vocabulaire dans un même cadre. En dessous, le bouton "
      + "au nom du format télécharge le document masqué ; sa flèche choisit "
      + "le format. Souvent, le travail s’arrête là."],
    [["b", "Reprendre dans le prompt"],
     " sous le cadre emporte le texte masqué et passe à la seconde vue."],
    [["b", "Continuer avec l’IA"],
     " : Assemblage du prompt, Réponse et Texte final côte à côte. Le "
      + "sélecteur en haut ramène à la première vue, le travail est "
      + "conservé."],
    [["b", "Nouveau"],
     " en haut à gauche vide tout et recommence depuis le début ; à la fin "
      + "de la vue IA, le même bouton s’appelle « Recommencer »."],
    "Dans une fenêtre étroite, les cadres sont empilés ; « Texte » et "
      + "« Vocabulaire » y sont deux onglets.",
  ]],
  ["tab", [
    ["Texte original",
     ["Coller du texte, l’écrire ou y glisser un ou plusieurs "
       + "fichiers : Word, Excel, PowerPoint, OpenDocument, PDF, images,"
       + " courriels, pages web et fichiers texte. La liste complète se "
       + "trouve plus bas, sous « Quels fichiers, à l’aller et au retour"
       + " ». Puis ",
       ["b", "Masquer"],
       ". Au plus {mb} Mo par fichier ; la durée dépend de la "
        + "longueur du texte et non de la taille du fichier. Environ 100 "
        + "pages (300 000 caractères) prennent à peu près une minute. Les "
        + "pages scannées et les images demandent plus de temps, car "
        + "MASCHERA doit d’abord les lire."]],
    ["Texte masqué",
     ["Le résultat. Chaque marqueur est coloré ; un clic droit "
        + "dessus le modifie ou le retire, un clic droit sur du texte "
        + "ordinaire le masque après coup. ",
       ["b", "Modifier"],
       " ouvre le texte à la correction manuelle, en laissant les "
        + "marqueurs en place. Pour un fichier, le bouton sous le "
        + "cadre le télécharge masqué. Dans une fenêtre étroite, « Texte » et « "
        + "Vocabulaire » sont deux onglets."]],
    ["Assemblage du prompt",
     ["Votre question à l’outil IA. En dessous, le cadre « Prompt & "
        + "texte masqué » montre ce qui sort réellement. ",
       ["b", "Tout copier et ouvrir …"],
       " met le tout dans le presse-papiers et ouvre le service "
        + "choisi. Une fois collé là-bas, le texte quitte votre appareil."]],
  ]],
  ["rot", "À partir d’ici, vous travaillez vous-même en ligne. Emportez "
      + "le prompt vers le service d’IA, travaillez là-bas jusqu’à ce "
      + "que le résultat vous convienne, puis revenez ici avec la "
      + "réponse."],
  ["tab", [
    ["Réponse",
     "Coller ici la réponse du service."],
    ["Fichier modifié",
     ["L’IA a modifié un fichier entier (Word, PowerPoint, Excel, OpenDocument ou texte) ? ",
       ["b", "Fichier"],
       " sous la réponse y remet les données réelles et le télécharge."]],
    ["Texte final",
     [["b", "Appliquer le vocabulaire"],
       " remet vos données réelles en place, via le vocabulaire."]],
  ]],

  ["h", "Quels fichiers, à l’aller et au retour"],
  ["tab", [
    ["Word, Excel, PowerPoint, OpenDocument, modèles compris",
     "Dans le même format. Retour avec les données réelles : oui."
      + " Extensions : docx, dotx, xlsx, xlsm, xltx, xltm, pptx, "
      + "potx, odt, ods, odp, ott, ots, otp."],
    ["Texte, HTML, CSV, JSON, XML, Markdown, YAML, sous-titres et autres fichiers texte",
     "Dans le même format. Retour avec les données réelles : oui."
      + " Extensions : txt, md, csv, json, tsv, html, htm, xml, yaml,"
      + " yml, ini, sql, log, tex, rst, adoc, srt, vtt."],
    ["Courriels, RTF, calendriers, contacts",
     "Comme texte (.txt). Retour avec les données réelles : oui, "
      + "comme texte."
      + " Extensions : eml, msg, mbox, rtf, ics, vcf."],
    ["PDF, même scanné",
     "Comme PDF caviardé. Retour avec les données réelles : non. Extensions : pdf."],
    ["Images : JPG, PNG, TIFF, WebP, AVIF, HEIC",
     "Comme image caviardée, TIFF de plusieurs pages comme PDF. "
      + "Retour avec les données réelles : non."
      + " Extensions : png, jpg, jpeg, bmp, tif, tiff, gif. WebP, "
      + "AVIF et HEIC sont convertis d’abord par le navigateur, s’il "
      + "les connaît."],
  ]],
  ["p", [["b", "Plusieurs fichiers à la fois"]]],
  ["ul", [
    "Déposez jusqu’à 30 fichiers ensemble, même de types "
      + "différents, et masquez une seule fois. La même personne reçoit"
      + " le même marqueur dans tous les fichiers.",
    "Le bouton « 5 fichiers avec tags » (sur mobile « ZIP avec tags"
      + " ») les télécharge ensuite tous masqués dans un ZIP, chacun "
      + "dans son format.",
    "Si l’IA les a modifiés, décompressez le ZIP et choisissez-les "
      + "tous ensemble avec « Fichier » sous la réponse. Vous recevez "
      + "un ZIP avec les données réelles.",
    "Si un fichier ne peut pas être masqué, MASCHERA le nomme avec "
      + "la raison. Les autres arrivent quand même.",
    "Dans le prompt, tous les fichiers forment un seul texte. Si "
      + "vous modifiez le texte original à la main, il ne reste que le "
      + "texte, sans ZIP.",
  ]],
  ["p", [["b", "Ce qui ne va pas"]]],
  ["ul", [
    "Les anciens formats DOC, XLS et PPT : enregistrez-les "
      + "d’abord en .docx, .xlsx ou .pptx.",
    "Les fichiers Office protégés par mot de passe. Pour un PDF, "
      + "MASCHERA demande le mot de passe.",
    "Les fichiers ZIP : décompressez-les d’abord.",
    "Les photos HEIC dans un navigateur qui ne connaît pas ce "
      + "format : enregistrez-les en JPG.",
  ]],

  ["h", "Ce qui arrive à votre fichier"],
  ["p", ["Pour l’IA, vous prenez le texte masqué. Si vous "
        + "avez besoin du document lui-même, le bouton à gauche de ",
       ["b", "Reprendre dans le prompt"],
       " le télécharge masqué, dans le même format. Chaque valeur du "
        + "vocabulaire est alors remplacée dans tout le fichier, y "
        + "compris aux endroits que le texte original n’affiche pas."]],
  ["tab", [
    ["Word",
     "La mise en forme, les tableaux et le gras restent. Chaque "
      + "marqueur est surligné en noir avec des lettres blanches. Sont "
      + "masqués aussi : en-têtes et pieds de page, notes de bas de "
      + "page, commentaires, zones de texte, texte supprimé du suivi "
      + "des modifications, adresses de liens et descriptions "
      + "d’images. Ce que vous modifiez à la main dans le texte masqué vaut "
      + "aussi pour le fichier. L’auteur, l’entreprise, les noms des "
      + "commentaires et l’aperçu sont supprimés."],
    ["PDF",
     "Chaque valeur reçoit une barre noire, le marqueur y figure en "
      + "blanc. La valeur est retirée de la page, pas seulement "
      + "cachée. Les pages scannées et les images du PDF sont lues par "
      + "reconnaissance de texte et caviardées de la même façon. "
      + "Propriétés, signets, notes, liens, champs de formulaire et "
      + "pièces jointes sont supprimés. Un PDF d’archivage (PDF/A) le "
      + "reste."],
    ["Scans et photos",
     "La reconnaissance de texte les lit même de travers, couchés "
      + "ou à l’envers, imprimés trop pâle ou photographiés dans "
      + "l’ombre, ainsi que les tableaux avec des lignes et les "
      + "formulaires avec une case par lettre. Elle peut se tromper : "
      + "veuillez vérifier le résultat."],
    ["Images",
     "MASCHERA lit les PNG, JPEG, WebP, BMP, TIFF et GIF par "
      + "reconnaissance de texte et caviarde le texte qu’ils "
      + "contiennent. L’image garde sa taille ; les données de "
      + "l’appareil photo comme le lieu et l’heure disparaissent. PNG "
      + "et JPEG gardent leur format, les autres reviennent en PNG."],
    ["PowerPoint, Excel, OpenDocument",
     "La mise en forme reste. Dans PowerPoint et OpenDocument, "
      + "chaque marqueur est surligné en noir ; les cellules Excel ne "
      + "le permettent pas. Sont masqués aussi : masques et "
      + "dispositions des diapositives, en-têtes et pieds de page, "
      + "commentaires, liens, notes, descriptions d’images, listes de "
      + "choix et graphiques, et le texte des images est caviardé. Ce "
      + "qui se trouve à côté du contenu, par exemple un commentaire, "
      + "figure à la fin du texte original. Une feuille qui porte le nom d’une "
      + "personne est renommée, références comprises. Un modèle "
      + "revient sous forme de modèle."],
    ["E-mail et texte",
     "Les fichiers texte, HTML, CSV et JSON reviennent dans le même "
      + "format, les courriels, RTF, calendriers et contacts comme "
      + "texte. Vous pouvez aussi copier le texte masqué."],
  ]],
  ["p", "MASCHERA ne reconnaît ni les photos, ni les visages, ni les "
      + "signatures. Ils restent dans le fichier, et un avis s’affiche "
      + "à la lecture."],
  ["p", "Pour finir, MASCHERA relit le fichier terminé, indépendamment "
      + "du masquage. S’il contient encore une valeur, vous recevez "
      + "quand même le fichier, et un avis indique le marqueur et "
      + "l’endroit, jamais la valeur. Vérifiez alors le fichier "
      + "vous-même et terminez le caviardage."],
  ["p", "Le fichier porte le nom de l’original, suivi de « "
      + "_masc_and_tags » ou « _black_no_tags ». S’il contient "
      + "un nom masqué, un avis le signale. Renommez alors le fichier avant de le transmettre."],

  ["h", "Avec tags ou caviardage"],
  ["p", "La flèche du bouton de téléchargement propose deux versions. "
      + "MASCHERA retient votre choix."],
  ["zwei", [
    ["Avec tags",
     "Le marqueur figure dans le bloc noir, par exemple "
      + "[FULLNAME_1]. Pensé pour travailler avec une IA : sa réponse "
      + "peut être rétablie via le vocabulaire."],
    ["Noirci",
     "À la place du marqueur, un bloc noir de même longueur pour "
      + "chaque valeur ; dans le PDF et l’image, une barre vide. Pensé "
      + "pour transmettre à des personnes. Ce fichier ne peut plus "
      + "être rétabli."],
  ]],

  ["h", "Les marqueurs"],
  ["p", "Un marqueur indique le type de la valeur et un numéro : "
      + "[FULLNAME_1], [DATE_2], [IBAN_1]. La même valeur reçoit le "
      + "même numéro dans tout le texte. Ainsi, l’IA voit aussi qu’il "
      + "s’agit deux fois de la même personne."],
  ["tab", [
    ["Personne",
     "Nom, prénom, profession, rôle familial, âge, sexe, état civil"],
    ["Origine et appartenance",
     "Nationalité, religion, lieu d’origine, statut de séjour, "
      + "autorisation, droit de vote, pays"],
    ["Adresse et lieu",
     "Rue, numéro, code postal, localité, numéros de bâtiment et de "
      + "logement (EGID, EWID), parcelle"],
    ["Contact",
     "E-mail, téléphone, adresse web, adresse IP, nom d’utilisateur"],
    ["Numéros officiels",
     "Numéro AVS, IDE, numéro de pièce d’identité, numéro de "
      + "commune, plaque"],
    ["Finances",
     "IBAN, carte de crédit, référence QR, montant"],
    ["Santé et assurance",
     "Carte d’assuré, numéro de patient, assurance sociale, police, "
      + "établissement de santé, RCC, GLN"],
    ["Procédure, temps, organisation",
     "Numéro de dossier et d’affaire, date, heure, organisation"],
  ]],
  ["p", ["Les cantons sont reconnus, mais jamais remplacés. Sous ",
       ["b", "Réglages"],
       " vous voyez tous les types et pouvez en désactiver. Dans le "
        + "texte, un clic droit sur un marqueur change son type ou le "
        + "retire."]],

  ["h", "Le vocabulaire"],
  ["p", ["Il retient quel marqueur correspond à quelle valeur et ne vit "
        + "que dans la fenêtre du navigateur. Dans le ",
       ["b", "Vocabulaire"],
       " vous voyez chaque marqueur avec sa valeur, corrigez une "
        + "valeur ou retirez un masque. Qui perd le vocabulaire ne "
        + "pourra plus jamais rétablir le texte. D’où le bouton ",
       ["b", "Télécharger"],
       ". Le fichier contient les valeurs réelles. Avec un mot de passe, "
        + "il est chiffré (AES-256), et MASCHERA le demande au chargement. "
        + "Sans ce mot de passe, il ne pourra plus jamais être ouvert. "
        + "Enregistré sans protection, sa place est là où se trouve aussi "
        + "l’original."]],

  ["h", "Limites : relisez vous-même"],
  ["merke", ["Le modèle peut ",
       ["b", "passer à côté"],
       " de données personnelles. Relisez le texte masqué ",
       ["b", "avant"],
       " de le transmettre. C’est le seul geste qu’aucun outil ne "
        + "fera à votre place."]],
  ["p", "Dans le doute, MASCHERA masque trop. Un nom de lieu qui "
      + "ressemble à un nom de famille sera remplacé. C’est voulu : un "
      + "mot remplacé en trop vous coûte un geste, un mot oublié coûte "
      + "les données d’une personne."],
  ["p", "À l’inverse, un résultat vide n’est pas un feu vert. Une "
      + "image ou une page scannée sans texte lisible est refusée au "
      + "lieu d’être déclarée « propre ». Là, il n’y a rien à "
      + "reconnaître, et non rien à trouver."],

  ["h", "Règles personnelles"],
  ["p", ["Numéros de dossier, numéros d’affaire, noms de projets "
        + "internes : ce qui n’existe que chez vous, aucun modèle ne le "
        + "connaît. Sous ",
       ["b", "Réglages → Règles personnelles"],
       " vous les saisissez en YAML. Les clés sont en anglais, pour "
        + "que le même fichier fonctionne dans toutes les langues "
        + "d’interface ; les valeurs restent dans la langue de vos "
        + "documents. L’interrupteur en dessous suspend les règles sans "
        + "les effacer."]],

  ["h", "Pourquoi rien ne sort"],
  ["p", "La détection se fait entièrement sur cet appareil. En "
      + "fonctionnement, rien n’est téléchargé et rien n’est envoyé, "
      + "ni polices, ni icônes, ni statistiques. Sans connexion "
      + "réseau, tout fonctionne, sauf l’ouverture du service IA."],
  ["p", "Une exception, c’est vous qui la choisissez : « Rechercher "
      + "des mises à jour » dans le menu demande une fois à GitHub le "
      + "numéro de la version la plus récente. Rien n’est envoyé, et "
      + "sans ce clic MASCHERA ne demande jamais."],
  ["p", "Selon le paquet, le modèle y est déjà, ou il est récupéré une "
      + "seule fois au premier démarrage : d’une source nommée, avec "
      + "une somme de contrôle, et seulement après votre accord. Vous "
      + "pouvez aussi refuser et le faire plus tard. Si la connexion est "
      + "coupée, MASCHERA reprend là où il s’était arrêté. Ensuite il "
      + "reste ici."],
  ["p", ["MASCHERA n’a aucun point d’accès qui expédie du texte, et il "
        + "n’y en aura pas. La sortie passe toujours par votre "
        + "presse-papiers : vous copiez, vous collez. Ce qui sort reste "
        + "ainsi visible. Le cadre ",
       ["b", "Prompt & texte masqué"],
       " montre exactement le texte qui parvient au service."]],
  ["p", "N’est écrit que ce que vous enregistrez expressément : vos "
      + "règles, vos modèles, vos préférences et vos réglages. Aucun "
      + "contenu de document, aucun vocabulaire, aucun journal."],

  ["h", "Pseudonymisation, pas anonymisation"],
  ["p", ["Via le vocabulaire, chaque masquage est réversible, et c’est "
        + "précisément ce qui rend l’outil utilisable. D’où le bouton ",
       ["b", "Masquer"],
       ". Un texte masqué n’est pas un texte anonyme : tant que le "
        + "vocabulaire existe, le lien avec la personne peut être "
        + "rétabli."]],
  ["p", ["L’outil est un logiciel libre. Qui trouve une erreur ou veut "
        + "contribuer : le code source est au menu sous ",
       ["b", "Code source sur GitHub"],
       "."]],
];

const HILFE_IT = [
  ["inhalt"],

  ["h", "Che cosa fa MASCHERA"],
  ["p", "MASCHERA sostituisce i dati personali con segnaposto, così "
      + "si può dare un testo o un documento a uno strumento IA senza "
      + "rivelarli. Da «Andrea Brülhart» diventa «[FULLNAME_1]». La "
      + "risposta dell’IA viene poi ripristinata da MASCHERA. Tutto "
      + "avviene su questo dispositivo."],
  ["skizze"],

  ["h", "Il percorso nella finestra"],
  ["p", ["La finestra ha due viste. In alto al centro si passa da ",
       ["b", "1 Mascherare"],
       " a ",
       ["b", "2 Continuare con l’IA"],
       " e viceversa. Il passo attuale ha un cerchio scuro, un "
        + "passo concluso un segno di spunta verde."]],
  ["ul", [
    [["b", "Mascherare"],
     ": a sinistra il testo originale, a destra il testo "
      + "mascherato e il vocabolario in un unico riquadro. Sotto, il "
      + "pulsante con il nome del formato scarica il documento mascherato; "
      + "la sua freccia sceglie il formato. Spesso il lavoro finisce qui."],
    [["b", "Riprendere nel prompt"],
     " sotto il riquadro porta con sé il testo mascherato e passa alla "
      + "seconda vista."],
    [["b", "Continuare con l’IA"],
     ": Composizione del prompt, Risposta e Testo finale uno accanto all’altro. "
      + "Il selettore in alto riporta alla prima vista, il lavoro resta."],
    [["b", "Nuovo"],
     " in alto a sinistra svuota tutto e ricomincia da capo; alla fine della "
      + "vista IA lo stesso pulsante si chiama «Ricominciare»."],
    "In una finestra stretta i riquadri stanno uno sotto l’altro; «Testo» "
      + "e «Vocabolario» vi sono due schede.",
  ]],
  ["tab", [
    ["Testo originale",
     ["Incollare il testo, scriverlo o trascinarvi uno o più file: "
       + "Word, Excel, PowerPoint, OpenDocument, PDF, immagini, e-mail, "
       + "pagine web e file di testo. L’elenco completo si trova più "
       + "sotto, in «Quali file, all’andata e al ritorno». Poi ",
       ["b", "Mascherare"],
       ". Al massimo {mb} MB per file; la durata dipende dalla "
        + "lunghezza del testo e non dalla dimensione del file. Circa "
        + "100 pagine (300 000 caratteri) richiedono circa un minuto. Le "
        + "pagine scansionate e le immagini richiedono più tempo, perché "
        + "MASCHERA deve prima leggerle."]],
    ["Testo mascherato",
     ["Il risultato. Ogni segnaposto è colorato; un clic destro lo "
        + "cambia o lo rimuove, un clic destro su testo normale lo "
        + "maschera a posteriori. ",
       ["b", "Modificare"],
       " apre il testo alla correzione a mano, lasciando i segnaposto "
        + "al loro posto. Per un file, il pulsante sotto il "
        + "riquadro lo scarica mascherato. Nella finestra stretta «Testo» e «Vocabolario» "
        + "sono due linguette."]],
    ["Composizione del prompt",
     ["La domanda allo strumento IA. Sotto, il riquadro «Prompt & "
        + "testo mascherato» mostra ciò che esce davvero. ",
       ["b", "Copiare tutto e aprire …"],
       " mette tutto negli appunti e apre il servizio scelto. "
        + "Incollato lì, il testo lascia il dispositivo."]],
  ]],
  ["rot", "Da qui in poi si lavora online. Portare il prompt al "
      + "servizio di IA, lavorare lì finché il risultato non "
      + "soddisfa, poi tornare qui con la risposta."],
  ["tab", [
    ["Risposta",
     "Incollare qui la risposta del servizio."],
    ["File modificato",
     ["L’IA ha modificato un file intero (Word, PowerPoint, Excel, OpenDocument o testo)? ",
       ["b", "File"],
       " sotto la risposta reinserisce i dati reali e scarica il file."]],
    ["Testo finale",
     [["b", "Applicare il vocabolario"],
       " reinserisce i dati reali, tramite il vocabolario."]],
  ]],

  ["h", "Quali file, all’andata e al ritorno"],
  ["tab", [
    ["Word, Excel, PowerPoint, OpenDocument, anche come modello",
     "Nello stesso formato. Ritorno con i dati reali: sì."
      + " Estensioni: docx, dotx, xlsx, xlsm, xltx, xltm, pptx, potx,"
      + " odt, ods, odp, ott, ots, otp."],
    ["Testo, HTML, CSV, JSON, XML, Markdown, YAML, sottotitoli e altri file di testo",
     "Nello stesso formato. Ritorno con i dati reali: sì."
      + " Estensioni: txt, md, csv, json, tsv, html, htm, xml, yaml, "
      + "yml, ini, sql, log, tex, rst, adoc, srt, vtt."],
    ["E-mail, RTF, calendari, contatti",
     "Come testo (.txt). Ritorno con i dati reali: sì, come testo."
      + " Estensioni: eml, msg, mbox, rtf, ics, vcf."],
    ["PDF, anche scansionato",
     "Come PDF annerito. Ritorno con i dati reali: no. Estensioni: pdf."],
    ["Immagini: JPG, PNG, TIFF, WebP, AVIF, HEIC",
     "Come immagine annerita, TIFF di più pagine come PDF. Ritorno "
      + "con i dati reali: no."
      + " Estensioni: png, jpg, jpeg, bmp, tif, tiff, gif. WebP, AVIF"
      + " e HEIC vengono convertiti prima dal browser, se li conosce."],
  ]],
  ["p", [["b", "Più file alla volta"]]],
  ["ul", [
    "Si possono trascinare insieme fino a 30 file, anche di tipi "
      + "diversi, e mascherarli una volta sola. La stessa persona "
      + "riceve lo stesso segnaposto in tutti i file.",
    "Il pulsante «5 file con tag» (sul cellulare «ZIP con tag») li "
      + "scarica poi tutti mascherati in uno ZIP, ciascuno nel proprio "
      + "formato.",
    "Se l’IA li ha modificati, basta decomprimere lo ZIP e "
      + "sceglierli tutti insieme con «File» sotto la risposta. Torna "
      + "uno ZIP con i dati reali.",
    "Se un file non si può mascherare, MASCHERA lo indica con il "
      + "motivo. Gli altri arrivano comunque.",
    "Nel prompt tutti i file formano un solo testo. Se il testo "
      + "originale viene modificato a mano, resta solo il testo, senza "
      + "ZIP.",
  ]],
  ["p", [["b", "Che cosa non funziona"]]],
  ["ul", [
    "I vecchi formati DOC, XLS e PPT: salvarli prima come .docx,"
      + " .xlsx o .pptx.",
    "I file Office con password. Per un PDF con password MASCHERA "
      + "la chiede.",
    "I file ZIP: decomprimerli prima.",
    "Le foto HEIC nei browser che non conoscono il formato: "
      + "salvarle come JPG.",
  ]],

  ["h", "Che cosa succede al file"],
  ["p", ["Per l’IA si prende il testo mascherato. Se serve "
        + "il documento stesso, il pulsante a sinistra di ",
       ["b", "Riprendere nel prompt"],
       " lo scarica mascherato, nello stesso formato. Ogni valore del "
        + "vocabolario viene sostituito nell’intero file, anche nei "
        + "punti che il testo originale non mostra."]],
  ["tab", [
    ["Word",
     "Formattazione, tabelle e grassetto restano. Ogni segnaposto è "
      + "evidenziato in nero con lettere bianche. Vengono mascherati "
      + "anche intestazioni e piè di pagina, note a piè di pagina, "
      + "commenti, caselle di testo, testo eliminato delle revisioni, "
      + "indirizzi dei link e descrizioni delle immagini. Ciò che "
      + "si modifica a mano nel testo mascherato vale anche per il file. Autore, "
      + "azienda, i nomi sui commenti e l’anteprima vengono rimossi."],
    ["PDF",
     "Ogni valore riceve una barra nera, con il segnaposto scritto "
      + "in bianco. Il valore viene tolto dalla pagina, non solo "
      + "coperto. Le pagine scansionate e le immagini nel PDF vengono "
      + "lette con il riconoscimento del testo e oscurate allo stesso "
      + "modo. Proprietà, segnalibri, note, link, campi modulo e "
      + "allegati vengono rimossi. Un PDF di archivio (PDF/A) resta "
      + "tale."],
    ["Scansioni e foto",
     "Il riconoscimento del testo le legge anche storte, di "
      + "traverso o capovolte, stampate troppo chiare o fotografate "
      + "in ombra, e legge tabelle con linee e moduli con una casella "
      + "per lettera. Può sbagliare: controllare sempre il "
      + "risultato."],
    ["Immagini",
     "MASCHERA legge PNG, JPEG, WebP, BMP, TIFF e GIF con il "
      + "riconoscimento del testo e oscura il testo che contengono. "
      + "L’immagine mantiene le sue dimensioni; i dati della "
      + "fotocamera come luogo e ora spariscono. PNG e JPEG mantengono "
      + "il loro formato, gli altri tornano come PNG."],
    ["PowerPoint, Excel, OpenDocument",
     "La formattazione resta. In PowerPoint e OpenDocument ogni "
      + "segnaposto è evidenziato in nero; le celle di Excel non lo "
      + "permettono. Vengono mascherati anche schemi e layout delle "
      + "diapositive, intestazioni e piè di pagina, commenti, link, note, "
      + "descrizioni delle immagini, elenchi a discesa e grafici, e il "
      + "testo nelle immagini viene oscurato. Ciò che sta accanto al "
      + "contenuto, per esempio un commento, si trova alla fine del "
      + "testo originale. Un foglio che porta il nome di una persona viene "
      + "rinominato insieme ai riferimenti. Un modello torna come "
      + "modello."],
    ["E-mail e testo",
     "File di testo, HTML, CSV e JSON tornano nello stesso formato, "
      + "e-mail, RTF, calendari e contatti come testo. Il testo "
      + "mascherato si può anche copiare."],
  ]],
  ["p", "MASCHERA non riconosce foto, volti e firme. Restano nel file, "
      + "e alla lettura compare un avviso."],
  ["p", "Alla fine MASCHERA rilegge il file finito, indipendentemente "
      + "dal mascheramento. Se contiene ancora un valore, il file arriva "
      + "comunque, e un avviso indica il segnaposto e dove si "
      + "trova, mai il valore. In quel caso controllare il file e "
      + "completare l’oscuramento."],
  ["p", "Il file si chiama come l’originale, con «_masc_and_tags» o "
      + "«_black_no_tags» in fondo. Se contiene un nome mascherato, "
      + "compare un avviso. In quel caso rinominare il file prima di passarlo ad altri."],

  ["h", "Con tag o oscuramento"],
  ["p", "La freccia del pulsante per scaricare offre due versioni. "
      + "MASCHERA ricorda la scelta."],
  ["zwei", [
    ["Con tag",
     "Il segnaposto sta nel blocco nero, per esempio [FULLNAME_1]. "
      + "Pensato per lavorare con un’IA: la sua risposta si può "
      + "ripristinare tramite il vocabolario."],
    ["Oscurato",
     "Al posto del segnaposto c’è un blocco nero, uguale per ogni "
      + "valore; nel PDF e nell’immagine una barra vuota. Pensato per "
      + "passarlo ad altre persone. Questo file non si può più "
      + "ripristinare."],
  ]],

  ["h", "I segnaposto"],
  ["p", "Un segnaposto indica il tipo del valore e un numero: "
      + "[FULLNAME_1], [DATE_2], [IBAN_1]. Lo stesso valore riceve lo "
      + "stesso numero in tutto il testo. Così anche l’IA vede che si "
      + "tratta due volte della stessa persona."],
  ["tab", [
    ["Persona",
     "Nome, nome proprio, professione, ruolo in famiglia, età, "
      + "sesso, stato civile"],
    ["Origine e appartenenza",
     "Nazionalità, religione, luogo d’origine, statuto di "
      + "soggiorno, permesso, diritto di voto, paese"],
    ["Indirizzo e luogo",
     "Via, numero civico, codice postale, località, numeri di "
      + "edificio e di abitazione (EGID, EWID), particella"],
    ["Contatti",
     "E-mail, telefono, indirizzo web, indirizzo IP, nome utente"],
    ["Numeri ufficiali",
     "Numero AVS, IDI, numero del documento d’identità, numero del "
      + "comune, targa"],
    ["Finanze",
     "IBAN, carta di credito, riferimento QR, importo"],
    ["Salute e assicurazione",
     "Tessera d’assicurato, numero del paziente, assicurazione "
      + "sociale, polizza, istituto sanitario, RCC, GLN"],
    ["Procedura, tempo, organizzazione",
     "Numero di dossier e di pratica, data, ora, organizzazione"],
  ]],
  ["p", ["I cantoni vengono riconosciuti, ma mai sostituiti. In ",
       ["b", "Impostazioni"],
       " si vedono tutti i tipi e si possono disattivare singolarmente. Nel testo un "
        + "clic destro su un segnaposto ne cambia il tipo o lo rimuove."]],

  ["h", "Il vocabolario"],
  ["p", ["Tiene nota di quale segnaposto sta per quale valore e vive "
        + "solo nella finestra del browser. Nel ",
       ["b", "Vocabolario"],
       " si vede ogni segnaposto con il suo valore, si corregge un valore o "
        + "si rimuove una maschera. Chi perde il vocabolario non potrà mai "
        + "più ripristinare il testo. Per questo il pulsante ",
       ["b", "Scaricare"],
       ". Il file contiene i valori reali. Con una password viene "
        + "cifrato (AES-256), e MASCHERA la chiede al caricamento. Senza "
        + "la password non si potrà mai più aprire. Salvato senza "
        + "protezione, va tenuto dove sta anche l’originale."]],

  ["h", "Limiti: il controllo resta necessario"],
  ["merke", ["Il modello può ",
       ["b", "non riconoscere"],
       " dati personali. Rileggere il testo mascherato ",
       ["b", "prima"],
       " di consegnarlo. È l’unico gesto che nessuno strumento può "
        + "fare al posto di chi lo usa."]],
  ["p", "Nel dubbio MASCHERA maschera troppo. Un nome di località che "
      + "sembra un cognome viene sostituito. È voluto: una parola "
      + "sostituita di troppo costa un gesto, una parola sfuggita "
      + "costa i dati di una persona."],
  ["p", "Al contrario, un esito vuoto non è un via libera. Un’immagine "
      + "o una pagina scansionata senza testo leggibile viene respinta "
      + "invece di essere dichiarata «pulita». Lì non c’è nulla da "
      + "riconoscere, non nulla da trovare."],

  ["h", "Regole proprie"],
  ["p", ["Numeri di dossier, numeri di pratica, nomi di progetti "
        + "interni: ciò che esiste solo in un’organizzazione, nessun modello lo "
        + "conosce. In ",
       ["b", "Impostazioni → Regole proprie"],
       " si inseriscono come YAML. Le chiavi sono in inglese, così lo "
        + "stesso file funziona in tutte le lingue dell’interfaccia; i "
        + "valori restano nella lingua dei documenti. "
        + "L’interruttore sotto sospende le regole senza cancellarle."]],

  ["h", "Perché non esce nulla"],
  ["p", "Il riconoscimento avviene interamente su questo dispositivo. "
      + "Durante l’uso non viene scaricato né inviato nulla, nemmeno "
      + "caratteri, icone o statistiche. Senza connessione di rete "
      + "funziona tutto, tranne l’apertura del servizio IA."],
  ["p", "Un’eccezione si sceglie a mano: «Cercare aggiornamenti» nel menu "
      + "chiede una volta a GitHub il numero della versione più "
      + "recente. Non viene inviato nulla, e senza questo clic "
      + "MASCHERA non chiede mai."],
  ["p", "A seconda del pacchetto il modello è già incluso, oppure "
      + "viene scaricato una sola volta al primo avvio: da una fonte "
      + "indicata, con somma di controllo, e solo dopo il "
      + "consenso. Si può anche rifiutare e farlo più tardi. Se la "
      + "connessione cade, MASCHERA riprende dal punto in cui si era "
      + "fermato. Dopodiché resta qui."],
  ["p", ["In MASCHERA non esiste alcun endpoint che spedisca testo, e "
        + "non ci sarà. La via verso l’esterno passa sempre dagli "
        + "appunti: si copia e si incolla a mano. Così resta visibile ciò che "
        + "esce. Il riquadro ",
       ["b", "Prompt & testo mascherato"],
       " mostra esattamente il testo che raggiunge il servizio."]],
  ["p", "Viene scritto solo ciò che si salva espressamente: le "
      + "regole, i modelli, le preferenze e le impostazioni. Nessun "
      + "contenuto di documento, nessun vocabolario, nessun registro."],

  ["h", "Pseudonimizzazione, non anonimizzazione"],
  ["p", ["Tramite il vocabolario ogni mascheratura è reversibile, ed è "
        + "proprio questo a rendere utile lo strumento. Per questo il "
        + "pulsante si chiama ",
       ["b", "Mascherare"],
       ". Un testo mascherato non è un testo anonimo: finché il "
        + "vocabolario esiste, il legame con la persona è ricostruibile."]],
  ["p", ["Lo strumento è software libero. Chi trova un errore o vuole "
        + "contribuire: il codice sorgente è nel menu sotto ",
       ["b", "Codice sorgente su GitHub"],
       "."]],
];

const HILFE_EN = [
  ["inhalt"],

  ["h", "What MASCHERA does"],
  ["p", "MASCHERA replaces personal data with placeholders so you can "
      + "hand a text or a document to an AI tool without giving the "
      + "data away. «Andrea Brülhart» becomes «[FULLNAME_1]». MASCHERA "
      + "then puts the real data back into the AI’s answer. Everything "
      + "runs on your device."],
  ["skizze"],

  ["h", "The way through the window"],
  ["p", ["The window has two views. At the top centre you switch between ",
       ["b", "1 Mask"],
       " and ",
       ["b", "2 Continue with AI"],
       ". The step you are in has a dark circle, a finished step a green "
        + "tick."]],
  ["ul", [
    [["b", "Mask"],
     ": on the left the original text, on the right the "
      + "masked text and the vocabulary in one box. Below it, the button "
      + "named after the file format downloads the masked document; its "
      + "arrow picks the format. Often the work ends there."],
    [["b", "Add to prompt"],
     " below the box takes the masked text along and switches to the "
      + "second view."],
    [["b", "Continue with AI"],
     ": Prompt assembly, Answer and Final text side by side. The switch "
      + "at the top takes you back, your work is kept."],
    [["b", "New"],
     " at the top left clears everything and starts over; at the end of the "
      + "AI view the same button is called “Start over”."],
    "In a narrow window the boxes stand one below the other; “Text” and "
      + "“Vocabulary” are two tabs there.",
  ]],
  ["tab", [
    ["Original text",
     ["Paste text, type it, or drag in one or more files: Word, "
       + "Excel, PowerPoint, OpenDocument, PDF, images, mail, web pages "
       + "and text files. The full list is further down under “Which "
       + "files work, there and back”. Then ",
       ["b", "Mask"],
       ". At most {mb} MB per file; how long it takes depends on the "
        + "text length, not the file size. About 100 pages (300,000 "
        + "characters) take roughly a minute. Scanned pages and images take "
        + "longer, because MASCHERA has to read them first."]],
    ["Masked text",
     ["The result. Every placeholder is coloured; a right-click "
        + "changes or removes it, a right-click on ordinary text masks "
        + "it after the fact. ",
       ["b", "Edit"],
       " opens the text for correction by hand; leave the "
        + "placeholders in place. For a file, the button below the "
        + "box downloads it masked. In a narrow window, «Text» and "
        + "«Vocabulary» are two tabs."]],
    ["Prompt assembly",
     ["Your question to the AI tool. Below it, the box «Prompt & "
        + "masked text» shows what actually goes out. ",
       ["b", "Copy all and open …"],
       " puts both on the clipboard and opens the chosen service. "
        + "Once pasted there, the text leaves your device."]],
  ]],
  ["rot", "From here you work online yourself. Take the prompt to the AI "
      + "service, work there until the result is right, then come back "
      + "here with the answer."],
  ["tab", [
    ["Answer",
     "Paste the service’s answer here."],
    ["Edited file",
     ["Did the AI edit a whole file (Word, PowerPoint, Excel, OpenDocument or text)? ",
       ["b", "File"],
       " below the answer puts the real details back into it and downloads it."]],
    ["Final text",
     [["b", "Apply vocabulary"],
       " puts your real data back in, through the vocabulary."]],
  ]],

  ["h", "Which files work, there and back"],
  ["tab", [
    ["Word, Excel, PowerPoint, OpenDocument, templates too",
     "In the same format. Back with the real details: yes."
      + " Extensions: docx, dotx, xlsx, xlsm, xltx, xltm, pptx, potx,"
      + " odt, ods, odp, ott, ots, otp."],
    ["Text, HTML, CSV, JSON, XML, Markdown, YAML, subtitles and other text files",
     "In the same format. Back with the real details: yes."
      + " Extensions: txt, md, csv, json, tsv, html, htm, xml, yaml, "
      + "yml, ini, sql, log, tex, rst, adoc, srt, vtt."],
    ["Mail, RTF, calendars, contacts",
     "As text (.txt). Back with the real details: yes, as text."
      + " Extensions: eml, msg, mbox, rtf, ics, vcf."],
    ["PDF, scanned ones too",
     "As a redacted PDF. Back with the real details: no. Extensions: pdf."],
    ["Images: JPG, PNG, TIFF, WebP, AVIF, HEIC",
     "As a redacted image, multi-page TIFF as a PDF. Back with the "
      + "real details: no."
      + " Extensions: png, jpg, jpeg, bmp, tif, tiff, gif. WebP, AVIF"
      + " and HEIC are converted by the browser first, if it knows "
      + "them."],
  ]],
  ["p", [["b", "Several files at once"]]],
  ["ul", [
    "Drop up to 30 files together, different types too, and mask "
      + "once. The same person gets the same placeholder in every file.",
    "The button “5 files with tags” (on a phone “ZIP with tags”) "
      + "then downloads all of them masked in one ZIP, each in its own "
      + "format.",
    "If the AI edited them, unpack the ZIP and choose them all "
      + "together with “File” below the answer. You get a ZIP with the "
      + "real details.",
    "If a file cannot be masked, MASCHERA names it and says why. "
      + "The others still arrive.",
    "In the prompt all files become one text. If you change the "
      + "original text by hand, only the text remains and there is no "
      + "ZIP.",
  ]],
  ["p", [["b", "What does not work"]]],
  ["ul", [
    "The old formats DOC, XLS and PPT: save them as .docx, .xlsx"
      + " or .pptx first.",
    "Office files with a password. For a PDF with a password, "
      + "MASCHERA asks for it.",
    "ZIP files: unpack them first.",
    "HEIC photos in browsers that do not know the format: save them"
      + " as JPG.",
  ]],

  ["h", "What happens to your file"],
  ["p", ["For the AI you take the masked text. If you need "
        + "the document itself, the button to the left of ",
       ["b", "Add to prompt"],
       " downloads it masked, in the same format. Every value in the "
        + "vocabulary is replaced throughout the file, including places "
        + "the original text does not show."]],
  ["tab", [
    ["Word",
     "Formatting, tables and bold stay. Every placeholder is "
      + "highlighted in black with white letters. Also masked: headers "
      + "and footers, footnotes, comments, text boxes, deleted text "
      + "from tracked changes, link addresses and image descriptions. "
      + "What you change by hand in the masked text applies to the file too. "
      + "Author, company, the names on comments and the preview image "
      + "are removed."],
    ["PDF",
     "Every value gets a black bar with the placeholder in white on "
      + "it. The value is removed from the page, not just covered. "
      + "Scanned pages and images in the PDF are read with text "
      + "recognition and redacted the same way. Properties, bookmarks, "
      + "notes, links, form fields and attachments are removed. An "
      + "archive PDF (PDF/A) stays one."],
    ["Scans and photos",
     "Text recognition reads them even when skewed, sideways or "
      + "upside down, faintly printed or photographed in shadow, and "
      + "also tables with ruled lines and forms with one box per "
      + "letter. It can misread: please check the "
      + "result."],
    ["Images",
     "MASCHERA reads PNG, JPEG, WebP, BMP, TIFF and GIF with text "
      + "recognition and redacts the text in them. The image keeps its "
      + "size; camera details such as place and time are dropped. PNG "
      + "and JPEG keep their format, the others come back as PNG."],
    ["PowerPoint, Excel, OpenDocument",
     "Formatting stays. In PowerPoint and OpenDocument every "
      + "placeholder is highlighted in black; Excel cells cannot be "
      + "highlighted that way. Also masked: slide masters and layouts, "
      + "headers and footers, comments, links, notes, image descriptions, "
      + "drop-down lists and charts, and text in images is redacted. What "
      + "sits beside the content, such as a comment, appears at the end "
      + "of the original text. A sheet named after a person "
      + "is renamed, references included. A template comes back as a "
      + "template."],
    ["Mail and text",
     "Text files, HTML, CSV and JSON come back in the same format; "
      + "mail, RTF, calendars and contacts come back as text. You can "
      + "also copy the masked text."],
  ]],
  ["p", "MASCHERA does not recognise photos, faces or signatures. They "
      + "stay in the file, and a notice says so when it is read."],
  ["p", "Finally, MASCHERA reads the finished file again, "
      + "independently of the masking. If a value is still in it, you "
      + "get the file anyway, and a notice names the placeholder and "
      + "where it is, never the value. Then check the file yourself "
      + "and finish the redaction."],
  ["p", "The file keeps the name of the original, with "
      + "«_masc_and_tags» or «_black_no_tags» at the end. If it "
      + "contains a masked name, a notice says so. Rename the file before passing it on."],

  ["h", "With tags or redacted"],
  ["p", "The arrow on the download button offers two versions. "
      + "MASCHERA remembers your choice."],
  ["zwei", [
    ["With tags",
     "The placeholder stands in the black block, for example "
      + "[FULLNAME_1]. Meant for working with an AI: its answer can be "
      + "restored through the vocabulary."],
    ["Redacted",
     "Instead of the placeholder there is a black block, the same "
      + "length for every value; in PDFs and images an empty bar. "
      + "Meant for passing on to people. This file can no longer be "
      + "restored."],
  ]],

  ["h", "The placeholders"],
  ["p", "A placeholder names the kind of value and a number: "
      + "[FULLNAME_1], [DATE_2], [IBAN_1]. The same value gets the "
      + "same number throughout the text. That way the AI can also see "
      + "that the same person is meant twice."],
  ["tab", [
    ["Person",
     "Name, first name, occupation, family role, age, sex, marital "
      + "status"],
    ["Origin and status",
     "Nationality, religion, place of origin, residence status, "
      + "permit, voting rights, country"],
    ["Address and place",
     "Street, house number, postcode, place, building and dwelling "
      + "numbers (EGID, EWID), plot"],
    ["Contact",
     "Email, phone, web address, IP address, user name"],
    ["Official numbers",
     "AHV number, UID, ID document number, municipality number, "
      + "number plate"],
    ["Finance",
     "IBAN, credit card, QR reference, amount"],
    ["Health and insurance",
     "Insurance card, patient number, social insurance, policy, "
      + "healthcare organisation, ZSR, GLN"],
    ["Case, time, organisation",
     "File and case number, date, time, organisation"],
  ]],
  ["p", ["Cantons are detected but never replaced. Under ",
       ["b", "Settings"],
       " you see all kinds and can switch single ones off. In the "
        + "text, a right-click on a placeholder changes its kind or "
        + "removes it."]],

  ["h", "The vocabulary"],
  ["p", ["It records which placeholder stands for which value, and "
        + "lives only in the browser window. In the ",
       ["b", "Vocabulary"],
       " you see every placeholder with its value, correct a value or "
        + "remove a mask. Whoever loses the vocabulary can never restore "
        + "the text. Hence the ",
       ["b", "Download"],
       " button. The file holds the real values. With a password it is "
        + "encrypted (AES-256), and MASCHERA asks for it when you upload "
        + "the file. Without that password it can never be opened again. "
        + "Saved without protection, it belongs where the original "
        + "belongs."]],

  ["h", "Limits: please check yourself"],
  ["merke", ["The model can ",
       ["b", "miss"],
       " personal data. Read the masked text ",
       ["b", "before"],
       " you pass it on. That is the one step no tool can take for "
        + "you."]],
  ["p", "When in doubt MASCHERA masks too much. A place name that "
      + "looks like a surname gets replaced. That is deliberate: one "
      + "word replaced too many costs you a moment, one word missed "
      + "costs a person’s data."],
  ["p", "Conversely, an empty finding is not an all-clear. An image or "
      + "scanned page without readable text is refused rather than "
      + "reported «clean». There is nothing to recognise there, not "
      + "nothing to find."],

  ["h", "Own rules"],
  ["p", ["File numbers, case numbers, internal project names: what "
        + "occurs only at your place, no model knows. Under ",
       ["b", "Settings → Own rules"],
       " you enter them as YAML. The keys are English so the same "
        + "file works in every interface language; the values stay in "
        + "the language of your documents. The switch below pauses the "
        + "rules without deleting them."]],

  ["h", "Why nothing goes out"],
  ["p", "Detection runs entirely on this device. In operation nothing "
      + "is fetched and nothing is sent: no fonts, no icons, no "
      + "statistics. Without a network connection everything works "
      + "except opening the AI service."],
  ["p", "One exception is yours to choose: “Check for updates” in the "
      + "menu asks GitHub once for the newest version number. Nothing "
      + "is sent along, and without that click MASCHERA never asks."],
  ["p", "Depending on the package the model is already inside, or it "
      + "is fetched once on first start: from a named source, with a "
      + "checksum, and only after you agree. You can also decline and "
      + "do it another time. If the connection drops, MASCHERA continues "
      + "where it stopped. After that it stays here."],
  ["p", ["MASCHERA has no endpoint that sends text, and there will not "
        + "be one. The way out always goes through your clipboard: you "
        + "copy, you paste. What leaves stays visible that way. The box ",
       ["b", "Prompt & masked text"],
       " shows exactly the text that reaches the service."]],
  ["p", "Only what you explicitly save is written: your rules, "
      + "templates, preferences and settings. No document content, no "
      + "vocabulary, no log."],

  ["h", "Pseudonymisation, not anonymisation"],
  ["p", ["Through the vocabulary every masking is reversible, which is "
        + "exactly what makes the tool usable. Hence the button is "
        + "called ",
       ["b", "Mask"],
       ". A masked text is not an anonymous text: as long as the "
        + "vocabulary exists, the link to the person can be restored."]],
  ["p", ["The tool is open software. If you find a fault or want to "
        + "contribute: the source code is in the menu under ",
       ["b", "Source code on GitHub"],
       "."]],
];

/* Das Impressum nennt nur den Namen — keine Adresse, keine Mail.
 * Erreichbar ist der Entwickler ueber den Quelltextverweis im Menue.
 *
 * Die Veroeffentlichungswache fuehrt die Ausnahme fuer den Namen in
 * `ZEILEN_AUSNAHMEN`, gueltig fuer DIESE Datei.
 */
const IMPRESSUM_DE = [
  ["h", "Verantwortlich für dieses Werkzeug"],
  ["tab", [
    ["Name", "Rodolfo Semprevivo"],
    ["Land", "Schweiz"],
    ["Web", "www.maschera.ch"],
  ]],

  ["h", "Zweck"],
  ["p", "MASCHERA ist ein Werkzeug zur lokalen Maskierung von "
      + "Personendaten in Schweizer Dokumenten. Es wird als offene "
      + "Software bereitgestellt."],

  ["h", "Datenbearbeitung"],
  ["p", "MASCHERA bearbeitet Ihre Dokumente ausschliesslich auf Ihrem "
      + "eigenen Gerät. Es werden keine Inhalte an den Herausgeber oder "
      + "an Dritte übermittelt, keine Nutzungsdaten erhoben und keine "
      + "Cookies gesetzt. Der Herausgeber erhält dadurch keine Kenntnis "
      + "von den bearbeiteten Daten und ist für sie nicht "
      + "Verantwortlicher im Sinne des DSG."],
  ["p", "Verantwortlich für die Daten bleiben Sie. Sobald Sie einen "
      + "maskierten Text in ein KI-Werkzeug einfügen, gelten die "
      + "Bedingungen jenes Anbieters."],

  ["h", "Haftung"],
  ["p", "MASCHERA wird ohne Gewähr bereitgestellt. Die Erkennung von "
      + "Personendaten erfolgt maschinell und ist nicht vollständig: sie "
      + "kann Angaben übersehen und maskiert im Zweifel zu viel. Die "
      + "Prüfung des maskierten Textes vor der Weitergabe liegt bei "
      + "Ihnen. Eine Haftung für Schäden aus der Verwendung ist im "
      + "gesetzlich zulässigen Rahmen ausgeschlossen."],

  ["h", "Datenquellen und Werke Dritter"],
  ["p", "Die Namenslisten, aus denen die Übungstexte für das Modell "
      + "entstehen, stammen aus offenen Daten: Nach- und Vornamen vom "
      + "Bundesamt für Statistik (BFS); Ortschaften, Postleitzahlen und "
      + "Strassen vom Bundesamt für Landestopografie (swisstopo); "
      + "Heimatorte vom Bundesamt für Justiz (BJ/EJPD), eCH-0135; "
      + "Firmennamen aus Zefix, Eidgenössisches Amt für das "
      + "Handelsregister (EHRA), über LINDAS, Bedingung "
      + "«Provide-the-Source»; Berufe vom BFS, CH-ISCO-19 mit dem "
      + "Berufsverzeichnis v1.2.4. Für Englisch nutzt MASCHERA die "
      + "ESCO-Klassifikation der Europäischen Kommission. Beide "
      + "Berufslisten sind angepasst (gefiltert und ergänzt)."],
  ["p", "Das Modell baut auf mmBERT-base von jhu-clsp auf (MIT). Trainiert ist es auch mit veränderten Texten von Wikinews (Deutsch und Französisch CC BY 2.5, Italienisch und Englisch CC BY 4.0). Teile "
      + "des Codes gehen auf rizzo-pii von Simone Rizzo zurück (MIT). "
      + "Mitgeliefert werden unter anderem onnxruntime (MIT), Flask "
      + "(BSD-3-Clause), tokenizers (Apache-2.0), PyMuPDF "
      + "(AGPL-3.0), PyQt6 (GPL-3.0) und die Schriften IBM Plex und Barlow "
      + "Condensed (SIL Open Font License). Die Lizenztexte aller "
      + "Bibliotheken liegen dem Paket bei (lizenzen-dritter.txt), im Flatpak "
      + "stehen sie in den Metadaten der einzelnen Bibliotheken."],

  ["h", "Lizenz und Quelltext"],
  ["p", "Der Quelltext ist einsehbar; die Adresse steht im Menü unter "
      + "«GitHub». Verwendete Werke Dritter sind dort mit ihren Lizenzen "
      + "aufgeführt."],
];

const IMPRESSUM_FR = [
  ["h", "Responsable de cet outil"],
  ["tab", [
    ["Nom", "Rodolfo Semprevivo"],
    ["Pays", "Suisse"],
    ["Web", "www.maschera.ch"],
  ]],

  ["h", "But"],
  ["p", "MASCHERA est un outil de masquage local de données personnelles "
      + "dans des documents suisses. Il est mis à disposition en tant que "
      + "logiciel ouvert."],

  ["h", "Traitement des données"],
  ["p", "MASCHERA traite vos documents exclusivement sur votre propre "
      + "appareil. Aucun contenu n’est transmis à l’éditeur ou à des "
      + "tiers, aucune donnée d’utilisation n’est collectée et aucun "
      + "cookie n’est déposé. L’éditeur n’a de ce fait aucune "
      + "connaissance des données traitées et n’en est pas responsable au "
      + "sens de la LPD."],
  ["p", "La responsabilité des données vous incombe. Dès que vous collez "
      + "un texte masqué dans un outil IA, les conditions de ce "
      + "fournisseur s’appliquent."],

  ["h", "Responsabilité"],
  ["p", "MASCHERA est fourni sans garantie. La reconnaissance des données "
      + "personnelles est automatique et n’est pas exhaustive : elle peut "
      + "omettre des indications et masque trop en cas de doute. La "
      + "vérification du texte masqué avant transmission vous incombe. "
      + "Toute responsabilité pour des dommages résultant de "
      + "l’utilisation est exclue dans les limites légales."],

  ["h", "Sources de données et œuvres de tiers"],
  ["p", "Les listes de noms dont sont tirés les textes d’entraînement du "
      + "modèle proviennent de données ouvertes : noms et prénoms de "
      + "l’Office fédéral de la statistique (OFS) ; localités, numéros "
      + "postaux et rues de l’Office fédéral de topographie (swisstopo) ; "
      + "lieux d’origine de l’Office fédéral de la justice (OFJ/DFJP), "
      + "eCH-0135 ; noms d’entreprises de Zefix, Office fédéral du "
      + "registre du commerce (OFRC), via LINDAS, condition "
      + "« Provide-the-Source » ; professions de l’OFS, CH-ISCO-19 avec "
      + "l’index des professions v1.2.4. Pour l’anglais, MASCHERA utilise "
      + "la classification ESCO de la Commission européenne. Les deux "
      + "listes de professions sont adaptées (filtrées et complétées)."],
  ["p", "Le modèle repose sur mmBERT-base de jhu-clsp (MIT). Il est aussi entraîné sur des textes modifiés de Wikinews (allemand et français CC BY 2.5, italien et anglais CC BY 4.0). Une partie "
      + "du code provient de rizzo-pii de Simone Rizzo (MIT). Sont "
      + "notamment fournis onnxruntime (MIT), Flask (BSD-3-Clause), "
      + "tokenizers (Apache-2.0), PyMuPDF (AGPL-3.0), "
      + "PyQt6 (GPL-3.0) et les polices IBM Plex et Barlow Condensed (SIL "
      + "Open Font License). Les textes de licence de toutes les "
      + "bibliothèques accompagnent le paquet (lizenzen-dritter.txt) ; dans le "
      + "Flatpak, ils figurent dans les métadonnées de chaque bibliothèque."],

  ["h", "Licence et code source"],
  ["p", "Le code source est consultable ; l’adresse figure au menu sous "
      + "« GitHub ». Les œuvres de tiers utilisées y sont listées avec "
      + "leurs licences."],
];

const IMPRESSUM_IT = [
  ["h", "Responsabile di questo strumento"],
  ["tab", [
    ["Nome", "Rodolfo Semprevivo"],
    ["Paese", "Svizzera"],
    ["Web", "www.maschera.ch"],
  ]],

  ["h", "Scopo"],
  ["p", "MASCHERA è uno strumento per la mascheratura locale di dati "
      + "personali in documenti svizzeri. È messo a disposizione come "
      + "software aperto."],

  ["h", "Trattamento dei dati"],
  ["p", "MASCHERA elabora i documenti esclusivamente sul dispositivo "
      + "dell’utente. Nessun contenuto viene trasmesso all’editore o a "
      + "terzi, non vengono raccolti dati d’uso e non vengono impostati "
      + "cookie. L’editore non ha quindi conoscenza dei dati trattati e "
      + "non ne è responsabile ai sensi della LPD."],
  ["p", "La responsabilità dei dati resta all’utente. Non appena si incolla un "
      + "testo mascherato in uno strumento IA, valgono le condizioni di "
      + "quel fornitore."],

  ["h", "Responsabilità"],
  ["p", "MASCHERA è fornito senza garanzia. Il riconoscimento dei dati "
      + "personali è automatico e non è completo: può tralasciare "
      + "indicazioni e nel dubbio maschera troppo. La verifica del testo "
      + "mascherato prima della trasmissione spetta all’utente. Ogni "
      + "responsabilità per danni derivanti dall’uso è esclusa nei limiti "
      + "di legge."],

  ["h", "Fonti dei dati e opere di terzi"],
  ["p", "Gli elenchi di nomi da cui nascono i testi di addestramento del "
      + "modello provengono da dati aperti: cognomi e nomi dall’Ufficio "
      + "federale di statistica (UST); località, numeri postali e vie "
      + "dall’Ufficio federale di topografia (swisstopo); luoghi di "
      + "attinenza dall’Ufficio federale di giustizia (UFG/DFGP), "
      + "eCH-0135; nomi di aziende da Zefix, Ufficio federale del "
      + "registro di commercio (UFRC), tramite LINDAS, condizione "
      + "«Provide-the-Source»; professioni dall’UST, CH-ISCO-19 con "
      + "l’indice delle professioni v1.2.4. Per l’inglese MASCHERA usa "
      + "la classificazione ESCO della Commissione europea. Entrambi gli "
      + "elenchi di professioni sono adattati (filtrati e completati)."],
  ["p", "Il modello si basa su mmBERT-base di jhu-clsp (MIT). È addestrato anche con testi modificati di Wikinews (tedesco e francese CC BY 2.5, italiano e inglese CC BY 4.0). Parti del "
      + "codice risalgono a rizzo-pii di Simone Rizzo (MIT). Sono "
      + "forniti tra l’altro onnxruntime (MIT), Flask (BSD-3-Clause), "
      + "tokenizers (Apache-2.0), PyMuPDF (AGPL-3.0), "
      + "PyQt6 (GPL-3.0) e i caratteri IBM Plex e Barlow Condensed (SIL "
      + "Open Font License). I testi di licenza di tutte le librerie "
      + "accompagnano il pacchetto (lizenzen-dritter.txt); nel Flatpak si "
      + "trovano nei metadati di ogni libreria."],

  ["h", "Licenza e codice sorgente"],
  ["p", "Il codice sorgente è consultabile; l’indirizzo si trova nel menu "
      + "sotto «GitHub». Le opere di terzi utilizzate vi sono elencate con "
      + "le rispettive licenze."],
];

const IMPRESSUM_EN = [
  ["h", "Responsible for this tool"],
  ["tab", [
    ["Name", "Rodolfo Semprevivo"],
    ["Country", "Switzerland"],
    ["Web", "www.maschera.ch"],
  ]],

  ["h", "Purpose"],
  ["p", "MASCHERA is a tool for masking personal data locally in Swiss "
      + "documents. It is provided as open software."],

  ["h", "Data processing"],
  ["p", "MASCHERA processes your documents exclusively on your own "
      + "device. No content is transmitted to the publisher or to third "
      + "parties, no usage data is collected and no cookies are set. The "
      + "publisher therefore gains no knowledge of the processed data and "
      + "is not its controller within the meaning of the FADP."],
  ["p", "Responsibility for the data remains yours. As soon as you paste "
      + "a masked text into an AI tool, that provider’s terms apply."],

  ["h", "Liability"],
  ["p", "MASCHERA is provided without warranty. Personal data is detected "
      + "automatically and not exhaustively: it can miss details and masks "
      + "too much when in doubt. Checking the masked text before passing "
      + "it on is up to you. Liability for damages arising from use is "
      + "excluded to the extent permitted by law."],

  ["h", "Data sources and third-party works"],
  ["p", "The name lists from which the model’s practice texts are made "
      + "come from open data: surnames and given names from the Swiss "
      + "Federal Statistical Office (BFS); localities, postcodes and "
      + "streets from the Federal Office of Topography (swisstopo); "
      + "places of origin from the Federal Office of Justice (BJ/EJPD), "
      + "eCH-0135; company names from Zefix, Federal Commercial Registry "
      + "Office (EHRA), via LINDAS, terms «Provide-the-Source»; job "
      + "titles from the BFS, CH-ISCO-19 with the occupation index "
      + "v1.2.4. For English, MASCHERA uses the ESCO classification of "
      + "the European Commission. Both job lists are adapted (filtered "
      + "and extended)."],
  ["p", "The model is built on mmBERT-base by jhu-clsp (MIT). It is also trained on modified Wikinews texts (German and French CC BY 2.5, Italian and English CC BY 4.0). Parts of "
      + "the code go back to rizzo-pii by Simone Rizzo (MIT). Shipped "
      + "with it are, among others, onnxruntime (MIT), Flask "
      + "(BSD-3-Clause), tokenizers (Apache-2.0), PyMuPDF "
      + "(AGPL-3.0), PyQt6 (GPL-3.0) and the fonts IBM Plex and Barlow "
      + "Condensed (SIL Open Font License). The licence texts of all "
      + "libraries come with the package (lizenzen-dritter.txt); in the Flatpak "
      + "they are in the metadata of each library."],

  ["h", "Licence and source code"],
  ["p", "The source code is open to inspection; the address is in the menu "
      + "under «GitHub». Third-party works used are listed there with "
      + "their licences."],
];

/* WILLKOMMEN (seit 2.2, Texte vom Anwender bestaetigt 23.10.2026).
 *
 * Je Sprache sechs Seiten: fuenf Staerken und der Schluss. Eine Seite ist
 * `[titel, text]`; Bild, Punkte, Knoepfe und «Nicht mehr anzeigen» baut
 * `willkommenZeigen()` in `js/start.js`. Seite 2 traegt dazu Titel und Text
 * fuer einen Server, `[titel, text, titelServer, textServer]`, weil «100%
 * lokal» dort nicht stimmt; ihr Bild heisst dann
 * `2s-…`. Das Bild der Seite n liegt unter
 * `willkommen/<sprache>/<n>-<hell|dunkel>.webp` (aufgenommen von
 * `tools/schirmbilder.py --willkommen`); der Schluss hat keines.
 *
 * Keine Gedankenstriche, Anrede mit «du», wie in der ganzen Oberflaeche.
 */
const WILLKOMMEN_DE = [
  ["Maskieren, KI fragen, zurückholen",
   "MASCHERA ersetzt Namen, Adressen und Nummern durch Platzhalter, bevor "
   + "Ihr Text zu einer KI geht. Die Antwort fügen Sie wieder ein, und "
   + "MASCHERA setzt die echten Werte zurück. Die KI sieht nur den maskierten Text, den Sie geprüft haben. "
   + "Dafür hat das Fenster zwei Ansichten: «Maskieren» und «Mit KI weiterarbeiten»."],
  ["Text oder ganze Datei",
   "Fügen Sie Text ein oder ziehen Sie eine Datei hinein: Word, PDF, Excel, "
   + "PowerPoint, OpenDocument, E-Mails und Bilder. Für die KI erhalten Sie den "
   + "maskierten Text. Das Dokument selbst laden Sie im selben Format herunter: "
   + "mit Tags wie das Word im Bild oder ganz geschwärzt wie das PDF. Bilder "
   + "werden mitgeschwärzt."],
  ["100% lokal, funktioniert auch ohne Internet",
   "Erkennung und Modell laufen auf Ihrem Gerät, ohne Grafikkarte. Auf dem "
   + "Server arbeitet MASCHERA nur im Arbeitsspeicher und speichert weder "
   + "Dokumente noch Wörterbücher noch Protokolle. MASCHERA sendet selbst "
   + "nichts, der Weg hinaus führt immer über Ihre Zwischenablage.",
   // Titel und Text auf einem Server (`lokal: false` in /api/zustand).
   "Speichert nichts, sendet nichts",
   "Auf diesem Server arbeitet MASCHERA nur im Arbeitsspeicher, ohne "
   + "Grafikkarte, und speichert weder Dokumente noch Wörterbücher noch "
   + "Protokolle. MASCHERA sendet selbst nichts, der Weg hinaus führt immer "
   + "über Ihre Zwischenablage."],
  ["Gebaut für schnelles Arbeiten",
   "Ziehen Sie das Fenster schmal und stellen Sie es als Seitenleiste neben Ihr "
   + "Mailprogramm oder Ihr Dokument. Unter Windows und Linux wartet "
   + "MASCHERA neben der Uhr, mit geladenem Modell."],
  ["Sie bestimmen, was maskiert wird",
   "Ein Rechtsklick maskiert ein Wort zusätzlich oder gibt es frei. Im "
   + "Vokabular prüfen und ergänzen Sie jeden Platzhalter. Was nie maskiert "
   + "werden soll, stellen Sie einmal ein. Jede Liste lässt sich durchsuchen, "
   + "und jede Kachel lässt sich vergrössern."],
  ["Ihr Ablauf, Ihre Werkzeuge",
   "Prompts, die Sie oft brauchen, speichern Sie als Vorlage. Ihre Chatbots "
   + "tragen Sie selbst ein: «Alles kopieren und öffnen» kopiert den Text und "
   + "öffnet gleich den Dienst, den Sie gewählt haben."],
  ["Im Vergleich",
   "So viele Personenangaben blieben lesbar, als alle vier Werkzeuge "
   + "dieselben Schweizer Texte bearbeiteten (Dezember 2026). MASCHERA ist für "
   + "Schweizer Dokumente gebaut und verdeckt dafür mehr als nötig. Kein "
   + "Werkzeug findet alles: Sehen Sie das Ergebnis immer an.",
   null, null,
   // Zahlen wie auf maschera.ch und im README (`#vergleich`), gleich gerundet.
   [["Lesbar geblieben", "MASCHERA", "GLiNER", "Presidio", "OpenAI"],
    ["Wikipedia,\n533 Angaben", "0,4 %", "11,8 %", "17,1 %", "82,6 %"],
    ["Alltag,\n201 Angaben", "0 %", "21,4 %", "30,8 %", "12,9 %"]]],
  ["Bereit?",
   "Probieren Sie es mit dem Beispiel aus, oder lesen Sie mehr auf www.maschera.ch."],
];

const WILLKOMMEN_FR = [
  ["Masquer, demander à l’IA, récupérer",
   "MASCHERA remplace les noms, adresses et numéros par des marqueurs avant "
   + "que votre texte parte vers une IA. Vous recollez la réponse, et MASCHERA y "
   + "remet les vraies valeurs. L’IA ne voit que le texte masqué que vous avez vérifié. "
   + "La fenêtre a pour cela deux vues : « Masquer » et « Continuer avec l’IA »."],
  ["Du texte ou un fichier entier",
   "Collez du texte ou glissez un fichier : Word, PDF, Excel, PowerPoint, "
   + "OpenDocument, courriels et images. Pour l’IA, vous recevez le texte masqué. "
   + "Le document lui-même se télécharge dans le même format : avec tags comme "
   + "le Word de l’image, ou entièrement caviardé comme le PDF. Les images sont "
   + "caviardées aussi."],
  ["100% local, fonctionne aussi sans Internet",
   "La détection et le modèle tournent sur votre appareil, sans carte "
   + "graphique. Sur le serveur, MASCHERA travaille uniquement en mémoire vive "
   + "et n’enregistre ni documents, ni dictionnaires, ni journaux. MASCHERA "
   + "n’envoie rien lui-même, la sortie passe toujours par votre presse-papiers.",
   // Titel und Text auf einem Server (`lokal: false` in /api/zustand).
   "Ne stocke rien, n’envoie rien",
   "Sur ce serveur, MASCHERA travaille uniquement en mémoire vive, sans "
   + "carte graphique, et n’enregistre ni documents, ni dictionnaires, ni "
   + "journaux. MASCHERA n’envoie rien lui-même, la sortie passe toujours "
   + "par votre presse-papiers."],
  ["Fait pour travailler vite",
   "Rendez la fenêtre étroite et placez-la en barre latérale à côté de votre "
   + "messagerie ou de votre document. Sous Windows et Linux, MASCHERA attend à "
   + "côté de l’horloge, modèle chargé."],
  ["C’est vous qui décidez ce qui est masqué",
   "Un clic droit masque un mot en plus ou le libère. Dans le vocabulaire, vous "
   + "vérifiez et complétez chaque marqueur. Ce qui ne doit jamais être "
   + "masqué, vous le réglez une fois. Chaque liste se filtre, et chaque tuile "
   + "s’agrandit."],
  ["Votre déroulement, vos outils",
   "Les prompts dont vous avez souvent besoin, vous les enregistrez comme modèles. "
   + "Vos chatbots, vous les ajoutez vous-même : « Tout copier et ouvrir » copie "
   + "le texte et ouvre aussitôt le service choisi."],
  ["En comparaison",
   "Voici combien de données personnelles sont restées lisibles quand les "
   + "quatre outils ont traité les mêmes textes suisses (décembre 2026). "
   + "MASCHERA est conçu pour les documents suisses et masque en contrepartie "
   + "plus que nécessaire. Aucun outil ne trouve tout : relisez toujours le "
   + "résultat.",
   null, null,
   // Zahlen wie auf maschera.ch und im README (`#vergleich`), gleich gerundet.
   [["Restées lisibles", "MASCHERA", "GLiNER", "Presidio", "OpenAI"],
    ["Wikipédia,\n533 données", "0,4 %", "11,8 %", "17,1 %", "82,6 %"],
    ["Documents courants,\n201 données", "0 %", "21,4 %", "30,8 %", "12,9 %"]]],
  ["Prêt ?",
   "Essayez avec l’exemple, ou lisez-en plus sur www.maschera.ch."],
];

const WILLKOMMEN_IT = [
  ["Mascherare, chiedere all’IA, recuperare",
   "MASCHERA sostituisce nomi, indirizzi e numeri con segnaposto prima che il "
   + "testo vada a un’IA. Si incolla di nuovo la risposta, e MASCHERA "
   + "rimette i valori reali. L’IA vede solo il testo mascherato già controllato. "
   + "Per questo la finestra ha due viste: «Mascherare» e «Continuare con l’IA»."],
  ["Testo o file intero",
   "Incollare del testo o trascinare un file: Word, PDF, Excel, PowerPoint, "
   + "OpenDocument, e-mail e immagini. Per l’IA c’è il testo mascherato. Il "
   + "documento stesso si scarica nello stesso formato: con i tag come il Word "
   + "nell’immagine, oppure annerito del tutto come il PDF. Anche le immagini "
   + "vengono annerite."],
  ["100% locale, funziona anche senza Internet",
   "Il riconoscimento e il modello girano su questo dispositivo, senza scheda "
   + "grafica. Sul server MASCHERA lavora solo nella memoria di lavoro e non "
   + "salva né documenti, né vocabolari, né registri. MASCHERA non invia "
   + "nulla da sé, la via d’uscita passa sempre dagli appunti.",
   // Titel und Text auf einem Server (`lokal: false` in /api/zustand).
   "Non salva nulla, non invia nulla",
   "Su questo server MASCHERA lavora solo nella memoria di lavoro, senza "
   + "scheda grafica, e non salva né documenti, né vocabolari, né registri. "
   + "MASCHERA non invia nulla da sé, la via d’uscita passa sempre dagli "
   + "appunti."],
  ["Fatto per lavorare in fretta",
   "Basta restringere la finestra e metterla come barra laterale accanto alla posta o "
   + "al documento. Su Windows e Linux MASCHERA aspetta accanto all’orologio, "
   + "con il modello caricato."],
  ["Cosa viene mascherato si decide qui",
   "Un clic destro maschera una parola in più o la libera. Nel vocabolario "
   + "si controlla e completa ogni segnaposto. Ciò che non va mai mascherato si "
   + "imposta una volta. Ogni elenco si può cercare e ogni riquadro si può "
   + "ingrandire."],
  ["Il proprio flusso, i propri strumenti",
   "I prompt usati spesso si salvano come modelli, i chatbot preferiti si "
   + "aggiungono a piacere: «Copiare tutto e aprire» copia il testo e apre subito il "
   + "servizio scelto."],
  ["A confronto",
   "Ecco quanti dati personali sono rimasti leggibili quando i quattro "
   + "strumenti hanno elaborato gli stessi testi svizzeri (dicembre 2026). "
   + "MASCHERA è fatto per i documenti svizzeri e in cambio maschera più del "
   + "necessario. Nessuno strumento trova tutto: il risultato va sempre "
   + "riletto.",
   null, null,
   // Zahlen wie auf maschera.ch und im README (`#vergleich`), gleich gerundet.
   [["Rimasti leggibili", "MASCHERA", "GLiNER", "Presidio", "OpenAI"],
    ["Wikipedia,\n533 dati", "0,4 %", "11,8 %", "17,1 %", "82,6 %"],
    ["Documenti quotidiani,\n201 dati", "0 %", "21,4 %", "30,8 %", "12,9 %"]]],
  ["Pronto?",
   "Provare l’esempio, o leggere di più su www.maschera.ch."],
];

const WILLKOMMEN_EN = [
  ["Mask, ask the AI, restore",
   "MASCHERA replaces names, addresses and numbers with placeholders before "
   + "your text goes to an AI. You paste the answer back, and MASCHERA puts "
   + "the real values back in. The AI only sees the masked text you have checked. "
   + "For this the window has two views: “Mask” and “Continue with AI”."],
  ["Text or a whole file",
   "Paste text or drag in a file: Word, PDF, Excel, PowerPoint, OpenDocument, "
   + "e-mails and images. For the AI, you get the masked text. The "
   + "document itself downloads in the same format: with tags like the Word file "
   + "in the picture, or fully blacked out like the PDF. Images are blacked out "
   + "too."],
  ["100% local, works without internet too",
   "Detection and model run on your device, without a graphics card. On the "
   + "server, MASCHERA works in memory only and stores no documents, no "
   + "vocabularies and no logs. MASCHERA never sends anything itself, the way "
   + "out always goes through your clipboard.",
   // Titel und Text auf einem Server (`lokal: false` in /api/zustand).
   "Stores nothing, sends nothing",
   "On this server, MASCHERA works in memory only, without a graphics "
   + "card, and stores no documents, no vocabularies and no logs. MASCHERA "
   + "never sends anything itself, the way out always goes through your "
   + "clipboard."],
  ["Built for working fast",
   "Make the window narrow and place it as a sidebar next to your mail or "
   + "document. On Windows and Linux, MASCHERA waits next to the clock with "
   + "the model loaded."],
  ["You decide what gets masked",
   "A right-click masks another word or unmasks it. In the vocabulary you "
   + "check and extend every placeholder. What should never be masked you "
   + "set once. Every list can be searched, and every tile can be enlarged."],
  ["Your workflow, your tools",
   "Save prompts you need often as templates. Add your own chatbots: «Copy "
   + "all and open» copies the text and opens the service you chose right "
   + "away."],
  ["How it compares",
   "This is how many personal details stayed readable when all four tools "
   + "processed the same Swiss texts (December 2026). MASCHERA is built for "
   + "Swiss documents and in return masks more than necessary. No tool finds "
   + "everything: always look at the result.",
   null, null,
   // Zahlen wie auf maschera.ch und im README (`#vergleich`), gleich gerundet.
   [["Left readable", "MASCHERA", "GLiNER", "Presidio", "OpenAI"],
    ["Wikipedia,\n533 details", "0.4 %", "11.8 %", "17.1 %", "82.6 %"],
    ["Everyday documents,\n201 details", "0 %", "21.4 %", "30.8 %", "12.9 %"]]],
  ["Ready?",
   "Try it with the example, or read more on www.maschera.ch."],
];

/* Acht Listen: Hilfe und Impressum in je vier Sprachen. Die Pruefung
 * verlangt, dass jede Sprache einen eigenen, nicht leeren Text hat.
 */
globalThis.MASCHERA_SEITEN = {
  hilfe: { de: HILFE_DE, fr: HILFE_FR, it: HILFE_IT, en: HILFE_EN },
  impressum: { de: IMPRESSUM_DE, fr: IMPRESSUM_FR,
               it: IMPRESSUM_IT, en: IMPRESSUM_EN },
  willkommen: { de: WILLKOMMEN_DE, fr: WILLKOMMEN_FR,
                it: WILLKOMMEN_IT, en: WILLKOMMEN_EN },
};
