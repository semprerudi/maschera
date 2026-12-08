# Sicherheit / Security

## Deutsch

### Unterstützte Version

| Version | Unterstützt |
|---|---|
| 2.9.x | ja |
| älter | nein |

### Eine Sicherheitslücke melden

Bitte **nicht** als öffentliches Issue. Nutzen Sie stattdessen die private
Meldung von GitHub: im Repository den Reiter **Security**, dann
**Report a vulnerability**. Die Meldung sieht nur, wer das Projekt betreut.

Eine erste Antwort ist innerhalb von **7 Tagen** zu erwarten. Wird die Lücke
bestätigt, folgt ein Fix in einer neuen 2.9.x-Fassung; die Meldung wird
danach gemeinsam mit dem Fix offengelegt.

### Bitte keine echten Personendaten

MASCHERA verarbeitet Dokumente mit Personendaten. **Hängen Sie keine echten
Dokumente und keine echten Personendaten an eine Meldung.** Eine
erfundene Probe, die den Fehler zeigt, genügt.

### Grenzen

- Das Fenster schützt seine Schnittstelle mit einem Sitzungsschlüssel je Start:
  Webseiten und andere Programme werden abgewiesen. Ein Programm, das unter
  demselben Benutzerkonto läuft, kann den Speicher des Fensters trotzdem lesen.
  «Im Browser öffnen» gibt dem Browser nur ein Einmal-Token, nie den Schlüssel
  (seit 2.9.0). Danach gilt der Schlüssel im Browser als Cookie, und ein Cookie
  kennt keinen Port: der Browser schickt es auch an andere Dienste auf
  `127.0.0.1`, die Sie im selben Browser öffnen.
  Im Serverbetrieb gehört eine Anmeldung vor den Dienst.
- Ist eine veröffentlichte Fassung fehlerhaft, wird sie nach `specs/12_pakete_release.md`
  («Ein Release zurückziehen») zurückgezogen und auf der Release-Seite markiert.
- Was MASCHERA schützt und wie, steht in [`specs/13_sicherheit.md`](specs/13_sicherheit.md),
  englisch zusammengefasst in [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md).

## English

### Supported version

| Version | Supported |
|---|---|
| 2.9.x | yes |
| older | no |

### Reporting a vulnerability

Please do **not** open a public issue. Use GitHub's private reporting
instead: open the **Security** tab of the repository, then **Report a
vulnerability**. Only the maintainers can see the report.

Expect a first answer within **7 days**. If the vulnerability is confirmed,
a fix follows in a new 2.9.x release, and the report is disclosed together
with the fix.

### Please send no real personal data

MASCHERA processes documents that contain personal data. **Do not attach
real documents or real personal data to a report.** An invented sample that
shows the problem is enough.

### Limits

- The window protects its interface with a session key per start: web pages
  and other programs are refused. A program running under the same user
  account can still read the window's memory. «Open in browser» gives the
  browser only a one-time token, never the key (from 2.9.0). After that the key
  lives in the browser as a cookie, and a cookie knows no port: the browser
  also sends it to other services on `127.0.0.1` that you open in the same
  browser. In server mode, put a login in front of the service.
- If a published release is faulty, it is withdrawn as described in
  `specs/12_pakete_release.md` («Ein Release zurückziehen») and marked on the release page.
- What MASCHERA protects and how is summarised in [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md).
