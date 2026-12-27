# Sicherheit

Englisch zusammengefasst in [`docs/THREAT_MODEL.md`](../docs/THREAT_MODEL.md)
(seit 2.9.0). Wer hier eine Prüfung nennt, nennt sie auch dort; `T-SPECS-14` hält das fest.

## Betrieb

| | |
|---|---|
| **Nur `127.0.0.1`** | `--host 0.0.0.0` ist möglich und warnt |
| **Serverseitig nichts aufbewahren** | der Dienst würde sonst zur Klartext-Datenbank |
| **Nichts nachladen** | keine Schriften, keine Bibliotheken von aussen. Benannte Ausnahmen: die Portprüfung, das Modell im Flatpak nach Zustimmung, «Nach Updates suchen» nur auf Klick über den Dienst |
| **Nichts senden** | `/api/senden` gibt es nicht; eingefügt wird von Hand |
| **Hinter einem Reverse Proxy** | nur mit Anmeldung davor; `MASCHERA_WIRT` nennt den Namen |

---

## Was das Werkzeug auf die Platte schreibt

> **Nichts wird geschrieben ausser den Einstellungen des Anwenders**, alle
> nach `~/.config/maschera/`, alle nur auf ausdrücklichen Befehl.

| Endpunkt | Datei |
|---|---|
| `PUT /api/regeln` | `regeln.yaml` |
| `PUT /api/vorlieben` | `klartext.json` |
| `PUT /api/vorlagen` | `vorlagen.json` |
| `PUT /api/einstellungen` | `einstellungen.json` |

Seit 2.8.0 schreiben alle vier über `pfade.schreibe_privat()`: der eigene Ordner bekommt
die Rechte 0700, jede Datei 0600, auch eine schon vorhandene. Regeln und Vorlagen können
Namen tragen. Ein eigener Pfad für `--regeln` behält die Rechte seines Ordners. Im
Container ist das Dateisystem schreibgeschützt, `/tmp` ein tmpfs mit `noexec`, `nosuid`
und `nodev`, ohne Fähigkeiten und ohne neue Rechte (`compose.yaml`,
`compose.traefik.yaml`). Prüfung: T-API-39, T-VERPACKUNG-43.

⚠️ **Der zweite Satz ist der wichtigere:** kein Dokumentinhalt, kein
Wörterbuch, kein Protokoll. Eine hochgeladene Datei bleibt im Speicher: der Dienst nimmt
sie nicht über eine temporäre Datei an (Werkzeug legte jede über 500 KB auf die Platte), und
PDF und Word gehen über stdin in den eigenen Leseprozess (seit 2.9.0, O8-G5, T-API-43), seit 3.0.0
auch Excel, PowerPoint und OpenDocument.
Der Befehl für den Leseprozess nimmt seit 3.1.0 nur die festen Lesearten und keinen Pfad,
der mit «-» beginnt; vorher prüfte nur der Kindprozess die Art (CodeQL, T-SCAN-PDF-14).
Bis 2.8 lag sie für die Dauer des Lesens im temporären Verzeichnis, und ein Absturz liess
sie dort liegen. Ein weiterer Fall, der
Text anfasst, ist durch diese Formulierung **nicht** gedeckt.

Alle vier prüfen gegen dieselbe Funktion, die später lädt. Eine abgelehnte
Eingabe lässt die bestehende Datei unberührt.

**Das Wörterbuch geht ebenfalls hinaus**, aber nicht über den Server:
«Vokabular herunterladen» erzeugt die Datei im Browser (`Blob`), der Dienst
sieht sie nie.

Dazu kommt ein Ort, der keine Einstellung ist: ein beim ersten Start
nachgeholtes Modell liegt unter `~/.local/share/maschera/modelle/`.

## Bedrohungen

| Bedrohung | Massnahme |
|---|---|
| Klartext verlässt das Gerät über MASCHERA | Kein Sendeweg im Code, `/api/senden` antwortet 404, `T-API-10` hält das fest |
| Eingeschleuster Code schickt Text fort | Kein `innerHTML` mit Serverdaten, kein `eval`, keine Inline-Skripte, dazu Content Security Policy auf jeder Antwort |
| Fremde Webseite spricht den lokalen Dienst an (DNS Rebinding) | Wirtsprüfung auf **allen** Endpunkten. `MASCHERA_WIRT` nennt weitere Namen, `*` schaltet sie mit lauter Warnung ab |
| Fremde Webseite im selben Browser schickt ein Formular (CSRF) | `POST` und `PUT` nur mit `Sec-Fetch-Site: same-origin` oder `none`, sonst mit passendem `Origin`. Sonst 403 `fremde_seite` (seit 2.5.1, T-API-31) |
| Anderes Programm auf demselben Rechner spricht den Dienst des Fensters an | Sitzungsschlüssel je Start: Cookie `HttpOnly`/`SameSite=Strict`, sonst 403 `sitzung_fehlt` auf allen `/api/`-Endpunkten (seit 2.8.0, T-API-40). «Im Browser öffnen» bringt ein Einmal-Token (eine Minute, ein Aufruf), nie den Schlüssel: die Adresse wird Argument eines Prozesses und stünde in der Prozessliste (seit 2.9.0, O8-G3, T-API-40). Grenzen: ein Programm desselben Benutzers kann den Speicher des Fensters lesen; ein Cookie kennt keinen Port, der Browser schickt es auch an andere Dienste auf `127.0.0.1`; Server- und Browserbetrieb haben keinen Schlüssel |
| Ein Programm nutzt `/v1` ohne Wissen des Anwenders, oder ein KI-Modell sieht über MCP den Klartext | `/v1` ist im Fenster aus, bis der Anwender es einschaltet; dann nur mit eigenem Schlüssel, gespeichert als sha256, ersetzbar und widerrufbar; der Sitzungsschlüssel öffnet `/v1` nicht (seit 3.0.0, T-SCHNITTSTELLE-3). Die MCP-Brücke gibt dem Modell nur maskierten Text und Hinweis-Schlüssel, nie Wörterbuch oder Werte; zurückgewandelt wird in eine neue Datei (T-SCHNITTSTELLE-4). Grenze: wer den Schlüssel hat, maskiert und bekommt das Wörterbuch, das ist der Zweck; ein Programm desselben Benutzers kann ihn aus der Konfiguration des KI-Programms lesen |
| Die gesicherte Vokabulardatei gerät in fremde Hände | Seit 3.5.0 auf Wunsch mit Passwort verschlüsselt (AES-256-GCM, PBKDF2-SHA256 mit 600 000 Runden, T-BEDIENUNG-3); eine veränderte Datei wird abgewiesen. Grenzen: freiwillig, und ein schwaches Passwort lässt sich durchprobieren |
| Dienst ist im Netz erreichbar | Vorgabe `127.0.0.1`. `0.0.0.0` warnt, im Netz nur mit Anmeldung davor |
| Benutzer eines Servers sehen oder ändern die Einstellungen anderer | Seit 2.9.0 mit `MASCHERA_BENUTZER_KOPF` ein Ordner je Benutzer (0700). Ohne gültige Kopfzeile 403, kein Rückfall auf den gemeinsamen Ordner; kein Name führt aus dem Ordner hinaus; ein fester Regelpfad bricht den Start ab. `T-API-44` |
| Gefälschte Benutzer-Kopfzeile | Der Dienst glaubt der Kopfzeile nur, weil er allein über den Proxy erreichbar ist: Port an `127.0.0.1`, der Proxy setzt sie selbst und überschreibt eine mitgeschickte (`tools/paket/LIESMICH.md`). MASCHERA kann das nicht selbst prüfen |
| Pfadausbruch beim Hochladen | Der Dateiname wird nie zum Pfad, auch keine Gerätenamen unter Windows |
| Fehlermeldungen verraten Serverdaten oder Text | Antworten nennen den Text einer Ausnahme nicht, und seit 3.0.0 auch die Konsole nicht (im Serverbetrieb sammelt Docker sie auf der Platte): dort stehen nur Schlüssel und Art der Ausnahme, auch bei einem Fehler, den kein Endpunkt fängt, und aus dem Leseprozess nur der Name der Ausnahme (T-API-47). Meldungen der Dokumentleser nennen nur den Dateinamen, nie den Pfad |
| Falsche Typen legen Endpunkte lahm | Ein JSON-Körper muss ein Objekt sein, Felder werden auf ihren Typ geprüft. Antwort 400 mit Schlüssel, nie 500. T-API-32 schickt jedem schreibenden Endpunkt aus der Routentabelle falsche Körper (T-API-31, T-API-32) |
| Präpariertes Word-XML (DTD, Entities, ZIP-Bombe, Verschachtelung) | Gelesen wird seit 2.5.1 in einem eigenen Prozess mit Zeitgrenze (Speichergrenze unter Linux und in Docker), verschachtelte Tabellen werden nicht mehr vervielfacht, mehr als 200 Ebenen abgewiesen. Eine DTD wird im ganzen Dokumentteil gesucht, auch in UTF-16, und abgewiesen. Ausgepackt wird höchstens 64 MB, stückweise und mit harter Grenze, denn die Grössenangabe im ZIP lässt sich fälschen. Kaputtes XML bricht mit Meldung ab |
| Präparierte Excel-, PowerPoint- oder OpenDocument-Datei (seit 3.0.0) | Derselbe Schutz wie bei Word, an einer Stelle (`core/dokumente/paket.py`): eigener Leseprozess, keine DTD (auch UTF-16), höchstens 200 Ebenen, doppelte Teilnamen abgewiesen, 64 MB XML je Teil **und** über alle Teile zusammen (Bilder und andere Teile seit 3.1.0 getrennt, 200 MB, T-API-67), damit hundert Blätter die Grenze nicht umgehen. Leere Wiederholungen in `.ods` werden nie ausgerollt. Prüfung T-DOKUMENTE-BUERO-7 |
| Ein Leser übersieht einen Scan | Scans liest die Texterkennung (seit 3.0.0). Findet sie nichts, ist das ein Fehler mit Begründung, keine leere Meldung |
| Besonders schützenswerte Daten werden versehentlich Klartext | Tags mit `bspd` verlangen `auch_bspd` |
| Gefälschtes Modell | Fester Commit, Prüfsumme je Datei beim Holen und bei jedem Start, seit 2.8.0 samt Gewichten (läuft neben dem Laden), nur `safetensors`. Geprüft wird ein Ordner mit dem Namen des Manifests; eigene Trainingsläufe nicht. Das ONNX-Modell liegt seit 3.0.0 in AppImage, Docker, Windows und macOS im Paket neben dem Code, ist wie dieser über `SHA256SUMS` gedeckt und wird beim Bau und bei jedem Start gegen `pruefsummen.json` geprüft. Flatpak und Arch holen es beim ersten Start; dort gilt die Liste im Datenordner nur, wenn sie dem Manifest des Programms gleicht, und Graph, Tokenizer und Pack werden vor dem Laden geprüft (T-MODELL-18). Seit 2.9.0 kommt das Modell nur über https; eine andere Adresse wird abgewiesen (T-MODELL-16) |
| Gefälschtes Paket | SHA256SUMS, SBOM, Signatur des Docker-Abbilds mit cosign. Seit 2.8.0 Sperrlisten mit Prüfsummen für jedes Python-Paket, die SBOM von Windows und macOS aus dem eingepackten Inhalt und ein signierter Herkunftsnachweis am Abbild (NFA-083), seit 2.9.0 auch für jede Datei des Release (`gh attestation verify`) |
| Veraltete Systembibliotheken im Docker-Abbild | Jeder Bau holt die Sicherheitsupdates von Debian (`apt-get upgrade`), pip ist entfernt. Vor dem Release prüft trivy das Abbild: von Hand im Routine-Check und seit 2.6.0 im Release-Workflow, wo eine Lücke mit Korrektur (hoch oder kritisch) das Release anhält, bevor das Abbild einen Namen bekommt |
| Zwei Bauten desselben Tags sind nicht Bit für Bit gleich | Bewusst: Sicherheitsupdates von Debian im Docker-Abbild gehen vor, und der ONNX-Export schwankt mit der PyTorch-Fassung (die Ergebnisse nicht). Was hinausging, belegen Prüfsummen, SBOM und Herkunftsnachweis |
| Dependency Confusion | Keine zusätzliche Paketquelle. torch (seit 3.0.0 nur noch für den ONNX-Export) kommt einzeln als Datei ohne Abhängigkeiten, alles andere nur von PyPI |
| Präpariertes PDF greift den Decoder an (CVE-2026-111497) | Drei Stufen in `core/dokumente/` (`pdf.py` mit `pdf_strom.py`, `leser.py`): Brotli-Namen vor dem Öffnen überschreiben, verdeckte Filter abweisen (auch jedes `/F` mit Verweis im Kopf eines Stroms, seit 2.5.1), Objekte und Ströme vor dem Textauszug prüfen. Seit 2.5.1 dahinter PyMuPDF 2.2 mit Brotli 1.2.1 und ein eigener Prozess mit Zeitgrenze und, unter Linux und in Docker, Speichergrenze, siehe EN-033. Seit 2.9.0 liest die Wache jeden Strom mit Filter so wie MuPDF (LZW, RunLength, Prädiktoren) und weist ab, was sie nicht lesen kann (T-VARIANTEN-5). Die Leser werden mit Fuzzing geprüft (`tools/fuzz_leser.py`, T-VARIANTEN-6) |
| Lücken im Browserteil des Flatpak (Qt WebEngine 6.9.0 bis 6.11.3: CVE-2026-111497, CVE-2026-124750, CVE-2026-141847 und weitere aus Chrome 156) | Das Fenster lädt nur die eigene Oberfläche von 127.0.0.1, die CSP verbietet alles andere: weder fremde Brotli-Daten noch fremde Zertifikate kommen an. Die Grundlage auf Flathub (`com.riverbankcomputing.PyQt.BaseApp//6.11`) trug am 23.12.2026 noch 6.11.2; vor jedem Release nachsehen. AppImage: Qt 6.12, nicht betroffen |
| Untergeschobenes Modell liest fremde Dateien (onnxruntime 1.21.0 bis 1.24.0, AIKIDO-2026-10181, ohne CVE) | Ein ONNX-Graph kann seine Gewichte ausserhalb des Modellordners suchen; behoben in 1.24.1. MASCHERA lädt nur das eigene Modell und prüft den Graph vor dem Laden gegen `pruefsummen.json` (T-MODELL-18). Wer beide Dateien ändern kann, kann auch das Programm ändern. onnxruntime bleibt auf 1.23.2, der letzten Fassung für Intel-Macs ab macOS 13.4 (EN-037); ein Wechsel braucht die Messung nach EN-039 |
| Präpariertes Bild greift Pillow an (CVE-2026-137940, nur Windows-Paket) | Die Lücke liegt in `ImageMath`, das weder MASCHERA noch eine Abhängigkeit aufruft; eine korrigierte Fassung gab es am 22.12.2026 noch nicht. Bilder aus Dokumenten liest PyMuPDF, nie Pillow |
| Telemetrie einer Bibliothek | PyMuPDF nur als Kern (`requirements-pdf.txt` mit `--no-deps`), ohne die Zusatzpakete mit onnxruntime. Abgeschaltet und per Prüfung festgehalten. onnxruntime ist seit 3.0.0 in jedem Paket, überall mit `ORT_DISABLE_TELEMETRY`. Hugging Face ist an allen Einstiegen offline geschaltet |
| Personendaten im öffentlichen Repository | Echte Dokumente liegen ausserhalb des Baums. Eine Wache prüft Pfade, Namen und interne Dateien vor jeder Veröffentlichung |

Das Verhalten beschreibt [07 API](07_api.md). Die Kopfzeilen jeder Antwort:

| Kopfzeile | Wert |
|---|---|
| `Content-Security-Policy` | `default-src`, `script-src`, `style-src`, `img-src` und `font-src` je `'self'`; `connect-src 'self'` plus Loopback; `object-src 'none'`; `base-uri 'none'`; `frame-ancestors 'none'`; `form-action 'self'` |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `no-referrer` |

## Schwachstellen melden

Der Weg steht in `SECURITY.md`: private Meldung über GitHub, erste Antwort
innert 7 Tagen, keine echten Personendaten in einer Meldung. Unterstützt wird nur
die aktuelle Fassungsreihe.

## Was im Betrieb nicht zugesagt wird

- Die Pseudonymisierung ist keine Anonymisierung. Ein übersehener Wert geht
  hinaus. Der Anwender prüft vor dem Kopieren.
- Die macOS-App ist nicht signiert. Den Windows-Installer signiert seit 3.1.0 der
  Release-Lauf mit einem Certum-Zertifikat (siehe [12 Pakete](12_pakete_release.md)).
- Vor dem produktiven Einsatz in einer Organisation gehört eine Beurteilung der
  zuständigen Datenschutzstelle dazu ([01 Ziele](01_ziele.md)).
