# Sicherheit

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

⚠️ **Der zweite Satz ist der wichtigere:** kein Dokumentinhalt, kein
Wörterbuch, kein Protokoll. Eine hochgeladene Datei liegt nur für die Dauer des Lesens in
einem temporären Verzeichnis. Ein weiterer Fall, der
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
| Dienst ist im Netz erreichbar | Vorgabe `127.0.0.1`. `0.0.0.0` warnt, im Netz nur mit Anmeldung davor |
| Pfadausbruch beim Hochladen | Der Dateiname wird nie zum Pfad, auch keine Gerätenamen unter Windows |
| Fehlermeldungen verraten Serverdaten | Antworten nennen den Text einer Ausnahme nicht, er steht nur im Protokoll. Meldungen der Dokumentleser nennen nur den Dateinamen, nie den Pfad |
| Falsche Typen legen Endpunkte lahm | Ein JSON-Körper muss ein Objekt sein, Felder werden auf ihren Typ geprüft. Antwort 400 mit Schlüssel, nie 500. T-API-32 schickt jedem schreibenden Endpunkt aus der Routentabelle falsche Körper (T-API-31, T-API-32) |
| Präpariertes Word-XML (DTD, Entities, ZIP-Bombe, Verschachtelung) | Gelesen wird seit 2.5.1 in einem eigenen Prozess mit Zeitgrenze (Speichergrenze unter Linux und in Docker), verschachtelte Tabellen werden nicht mehr vervielfacht, mehr als 200 Ebenen abgewiesen. Eine DTD wird im ganzen Dokumentteil gesucht, auch in UTF-16, und abgewiesen. Ausgepackt wird höchstens 64 MB, stückweise und mit harter Grenze, denn die Grössenangabe im ZIP lässt sich fälschen. Kaputtes XML bricht mit Meldung ab |
| Ein Leser übersieht einen Scan | Scan ohne Textebene ist ein Fehler mit Begründung, keine leere Meldung |
| Besonders schützenswerte Daten werden versehentlich Klartext | Tags mit `bspd` verlangen `auch_bspd` |
| Gefälschtes Modell | Fester Commit, Prüfsumme je Datei, nur `safetensors` |
| Gefälschtes Paket | SHA256SUMS, SBOM, Signatur des Docker-Abbilds mit cosign |
| Veraltete Systembibliotheken im Docker-Abbild | Jeder Bau holt die Sicherheitsupdates von Debian (`apt-get upgrade`), pip ist entfernt. Vor dem Release prüft trivy das Abbild: von Hand im Routine-Check und seit 2.6.0 im Release-Workflow, wo eine Lücke mit Korrektur (hoch oder kritisch) das Release anhält, bevor das Abbild einen Namen bekommt |
| Dependency Confusion | Keine zusätzliche Paketquelle. torch kommt einzeln als Datei ohne Abhängigkeiten, alles andere nur von PyPI |
| Präpariertes PDF greift den Decoder an (CVE-2026-111497) | Drei Stufen in `core/dokumente.py`: Brotli-Namen vor dem Öffnen überschreiben, verdeckte Filter abweisen (auch jedes `/F` mit Verweis im Kopf eines Stroms, seit 2.5.1), Objekte und Ströme vor dem Textauszug prüfen. Seit 2.5.1 dahinter PyMuPDF 2.2 mit Brotli 1.2.1 und ein eigener Prozess mit Zeitgrenze und, unter Linux und in Docker, Speichergrenze, siehe EN-033 |
| Telemetrie einer Bibliothek | PyMuPDF nur als Kern (`requirements-pdf.txt` mit `--no-deps`), ohne die Zusatzpakete mit onnxruntime. Abgeschaltet und per Prüfung festgehalten. onnxruntime ist nur im Mac-Paket für Intel, dort mit `ORT_DISABLE_TELEMETRY`. Hugging Face ist an allen Einstiegen offline geschaltet |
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
- Der Windows-Installer und die macOS-App sind nicht signiert.
- Vor dem produktiven Einsatz in einer Organisation gehört eine Beurteilung der
  zuständigen Datenschutzstelle dazu ([01 Ziele](01_ziele.md)).
