# MASCHERA: Datenblatt IT-Sicherheit

Für die IT-Sicherheit und den Datenschutz einer Organisation, die MASCHERA als
Server betreiben will. Stand: Fassung 3.1.0. Englisch: [DATASHEET.md](DATASHEET.md),
französisch: [FICHE_TECHNIQUE.md](FICHE_TECHNIQUE.md), italienisch: [SCHEDA_TECNICA.md](SCHEDA_TECNICA.md).
Die Einrichtung beschreibt [SERVERBETRIEB.md](SERVERBETRIEB.md).

Jede Aussage hier hat eine Prüfung im Code oder eine Fundstelle; die Kennungen in
Klammern (`T-…`) stehen in [`specs/erzeugt/testkatalog.md`](../specs/erzeugt/testkatalog.md).
Weicht dieses Blatt vom Code oder von [`specs/13_sicherheit.md`](../specs/13_sicherheit.md)
ab, gelten Code und Kapitel 13.

## Was MASCHERA tut

MASCHERA ersetzt Personendaten in einem Text (Namen, Adressen, AHV-Nummern, IBAN und
mehr, 47 Arten) durch Platzhalter wie `[FULLNAME_1]`. Den maskierten Text kopiert
die Person von Hand in einen KI-Dienst, die Antwort fügt sie wieder ein, und MASCHERA
setzt die echten Werte zurück. **Das ist Pseudonymisierung, keine Anonymisierung:**
über das Wörterbuch ist sie umkehrbar, und eine übersehene Angabe geht mit dem Text
hinaus. Die Person prüft den maskierten Text, bevor sie ihn weitergibt.

| | |
|---|---|
| Lizenz | AGPL-3.0, Quellcode auf GitHub (`semprerudi/maschera`) |
| Betriebsform hier | Docker-Abbild `ghcr.io/semprerudi/maschera`, auf eigener Infrastruktur |
| Sprachen | Deutsch, Französisch, Italienisch, Englisch |
| Erkennung | ein Sprachmodell (im Abbild) und feste Muster mit Prüfziffern, beides im Dienst |
| Rechenwerk | CPU, x86-64; keine Grafikkarte nötig |

## Datenflüsse

```
Browser ──HTTPS──> Anmelde-Proxy der Organisation ──HTTP──> MASCHERA (Container)
   │                                                            │
   │ maskierten Text von Hand einfügen                          └─ keine Verbindung hinaus
   v
KI-Dienst (von der IT festgelegt)
```

- **MASCHERA sendet nichts an einen KI-Dienst.** Es gibt keinen Endpunkt dafür;
  `/api/senden` antwortet mit 404 (`T-API-10`). Eingefügt wird von Hand.
- **Keine Verbindung hinaus**, mit einer Ausnahme: «Nach Updates suchen» fragt auf
  Klick bei GitHub nach der neuesten Fassung. Die IT schaltet das mit einer Vorgabe ab,
  dann fragt der Dienst nie (`T-API-45`). Das Modell liegt im Abbild; Hugging Face
  ist an jedem Einstieg offline geschaltet.
- **Keine Telemetrie.** Keine Schriften von aussen (IBM Plex liefert der Dienst selbst), keine fremden Skripte, keine Zählpixel.
  Eine Content Security Policy erlaubt nur die eigene Adresse.

## Was gespeichert wird

| | |
|---|---|
| Dokumente, maskierte Texte, Wörterbuch | **nie.** Ein hochgeladenes Dokument bleibt im Arbeitsspeicher; Office-Dateien, PDF und Bilder gehen über die Standardeingabe in einen eigenen Leseprozess und berühren das temporäre Verzeichnis nicht (`T-API-43`). Das Wörterbuch zum Herunterladen entsteht im Browser |
| Zugriffsprotokoll | **keines.** Ohne `--access-logfile`, Werkzeug-Protokoll abgeschaltet. Ins Containerprotokoll gehen Start- und Fehlermeldungen, nie ein Dokumentinhalt |
| Einstellungen | nur auf ausdrücklichen Befehl der Person: Vorlagen, eigene Regeln, Klartext-Vorlieben, Einstellungen. Im Volumen `/home/maschera/.config/maschera`, je Benutzer ein eigener Ordner mit Rechten 0700, Dateien 0600 (`T-API-39`, `T-API-44`) |
| Fehlerereignisse | die letzten fünf, nur im Speicher: Uhrzeit, Schlüssel, Art der Ausnahme, nie ihr Text. Unter einem nicht lokalen Namen leer (`T-API-41`) |

Vorlagen und eigene Regeln können Namen enthalten, wenn eine Person sie so schreibt.
Das Volumen gehört deshalb in die Sicherung und unter dieselben Regeln wie andere
Arbeitsdaten.

## Zugang und Benutzer

- **MASCHERA hat keine eigene Anmeldung.** Vor den Dienst gehört der Anmelde-Proxy
  der Organisation (OIDC, etwa Entra ID über oauth2-proxy, Authelia, Authentik).
- **Benutzer kommen vom Proxy.** `MASCHERA_BENUTZER_KOPF` nennt die Kopfzeile mit dem
  Benutzernamen. Ohne gültige Kopfzeile antwortet der Dienst auf alles mit 403, ohne
  Rückfall auf einen gemeinsamen Ordner (`T-API-44`).
- **Der Dienst glaubt der Kopfzeile, weil er nur über den Proxy erreichbar ist.** Das
  muss der Betrieb sicherstellen: Port nur an `127.0.0.1` oder gar nicht veröffentlicht,
  und der Proxy überschreibt eine vom Browser mitgeschickte Kopfzeile. MASCHERA kann
  das nicht selbst prüfen.
- **Namensprüfung:** `MASCHERA_WIRT` nennt den Namen, unter dem der Dienst erreichbar
  ist; jeder andere `Host:` bekommt 403 (Schutz gegen DNS-Rebinding). Schreibende
  Anfragen von fremden Seiten werden abgewiesen (`T-API-31`).

## Vorgaben der IT

Ein schreibgeschützt eingehängter Ordner (`/etc/maschera`) legt fest, was keine Person
ändern kann (`T-API-45`, `T-OBERFLAECHE-101`):

| Vorgabe | Wirkung |
|---|---|
| `update_suche: false` | der Dienst fragt nie bei GitHub nach |
| `pflicht_tags` | diese Arten bleiben immer maskiert, auch für ein einzelnes Dokument |
| `dienste` | nur diese KI-Dienste stehen zur Auswahl |
| `hinweis`, `hinweis_link` | ein Satz je Sprache und ein Verweis, etwa auf die KI-Weisung |
| `regeln.yaml` | eigene Muster der Organisation (Kunden-, Dossiernummern), für alle, nicht abschaltbar |

Eine fehlerhafte Vorgabe bricht den Start ab, mit dem Grund im Containerprotokoll.
So gilt nie still eine Vorgabe nicht.

### Verteilung auf Windows-Rechner

Der signierte Installer lässt sich über Intune, SCCM oder eine Gruppenrichtlinie ohne Fenster für
alle Konten eines Rechners installieren (seit 3.1.0, erhöhte Sitzung):

```powershell
MASCHERA-latest-x64-setup.exe /ALLUSERS /VERYSILENT /NORESTART
```

Dieselben Vorgaben liest die Windows-Fassung aus `C:\ProgramData\MASCHERA`. Ohne `/ALLUSERS`
installiert sich MASCHERA nur für die angemeldete Person, ohne Administratorrechte.

## Container

| | |
|---|---|
| Grundlage | `python:3.13-slim`, festgelegt über die Prüfsumme; bei jedem Bau mit den Sicherheitsupdates von Debian |
| Benutzer | `maschera` (UID 10001), nicht root |
| Vorlage `compose.yaml` | Dateisystem nur lesbar, `/tmp` als tmpfs mit `noexec`, `nosuid`, `nodev`; alle Capabilities entzogen; `no-new-privileges`; Arbeitsspeicher auf 6 GB begrenzt (`T-VERPACKUNG-43`) |
| Port | 4141 im Container; die Vorlage veröffentlicht ihn nur an `127.0.0.1` |
| Gesundheitsprüfung | `GET /api/zustand` alle 30 Sekunden |
| Grösse | rund 3,1 GB, das Modell eingeschlossen |
| Gleichzeitigkeit | ein Dokument zur Zeit; weitere Anfragen warten |

## Lieferkette

- **Signiertes Abbild:** cosign ohne eigenen Schlüssel, gebunden an den Release-Ablauf
  auf GitHub; dazu ein signierter Herkunftsnachweis (SLSA). Die Prüfbefehle stehen in
  [SERVERBETRIEB.md](SERVERBETRIEB.md).
- **SBOM** (SPDX) für das Abbild bei jedem Release.
- **Schwachstellensuche:** trivy prüft das Abbild im Release-Ablauf und hält bei einem
  behebbaren Befund «hoch» oder «kritisch» an.
- **Abhängigkeiten** fest mit Prüfsumme (`--require-hashes`), kein zusätzlicher
  Paketindex ausser dem von PyTorch für die CPU-Fassung, nur beim Bauen (ONNX-Export);
  die Pakete laufen ohne PyTorch.
- **Modell** mit fester Fassung, Prüfsumme je Datei, nur `safetensors`, nur über https (`T-MODELL-12`, `T-MODELL-15`, `T-MODELL-16`).
- **Eingaben:** Office-Dateien (Word, Excel, PowerPoint, OpenDocument), PDF und Bilder
  werden in eigenen Prozessen mit Zeit- und
  Speichergrenze gelesen, Mails (`.eml`, `.msg`, `.mbox`) im Dienst selbst, mit der
  Grössengrenze des Uploads; DTD, ZIP-Bomben und tiefe Verschachtelung werden abgewiesen.
  Die Leser werden mit Fuzzing geprüft (`T-VARIANTEN-6`).

## Wie gut die Erkennung ist

Gemessen mit dem mitgelieferten Modell; Zahlen und Verfahren im [README](../README.de.md).
Auf 2000 erzeugten Texten blieben 0,01 % der Zeichen aus Personenangaben lesbar; auf
neun echten Dokumenten wurde keine der 280 Angaben übersehen, auf 40 Wikipedia-Biografien
blieben 0,8 % der Angaben teilweise lesbar. Echte Dokumente der Organisation können anders
ausfallen. Darum bleibt die Durchsicht vor dem Weitergeben Pflicht.

## Schwachstellen melden, Unterstützung

- Meldung privat über GitHub (Reiter **Security**, **Report a vulnerability**),
  erste Antwort innerhalb von 7 Tagen. Einzelheiten: [SECURITY.md](../SECURITY.md).
- Unterstützt ist die neueste Reihe; ältere Reihen bekommen keine Korrekturen.
- Kein Wartungsvertrag, keine zugesicherte Verfügbarkeit. Wer das braucht, spricht
  vorher mit dem Entwickler.

## Was nicht zugesichert ist

- Vollständige Erkennung. Eine übersehene Angabe geht mit dem Text hinaus.
- Schutz vor einem Angreifer mit Zugang zum Server oder zum Volumen.
- Eine Beurteilung nach revDSG oder DSGVO für den konkreten Einsatz. Die gehört vor
  dem produktiven Einsatz zur Datenschutzstelle der Organisation.
