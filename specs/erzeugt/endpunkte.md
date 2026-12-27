<!-- Erzeugt von tools/specs_bauen.py aus dem Code. Nicht von Hand aendern. -->

# Endpunkte

Aus den Dekoratoren in `app/oberflaeche.py` und `app/dienst_*.py`. Der Vertrag steht in [07_api.md](../07_api.md).

| Methode | Pfad | Datei | Beschreibung |
|---|---|---|---|
| GET | `/` | `app/oberflaeche.py` | Die Oberflaeche, mit dem gewaehlten Thema schon im `<html>`. |
| GET | `/<path:datei>` | `app/oberflaeche.py` |  |
| POST, PUT, DELETE, PATCH | `/api/<path:rest>` | `app/oberflaeche.py` |  |
| GET | `/api/regeln` | `app/dienst_einstellungen.py` |  |
| PUT | `/api/regeln` | `app/dienst_einstellungen.py` |  |
| GET | `/api/vorlieben` | `app/dienst_einstellungen.py` |  |
| PUT | `/api/vorlieben` | `app/dienst_einstellungen.py` |  |
| GET | `/api/vorlagen` | `app/dienst_einstellungen.py` |  |
| PUT | `/api/vorlagen` | `app/dienst_einstellungen.py` |  |
| GET | `/api/einstellungen` | `app/dienst_einstellungen.py` |  |
| PUT | `/api/einstellungen` | `app/dienst_einstellungen.py` |  |
| POST | `/api/schnittstelle` | `app/dienst_einstellungen.py` | Einschalten, oder einen neuen Schluessel: der alte gilt danach |
| DELETE | `/api/schnittstelle` | `app/dienst_einstellungen.py` |  |
| POST | `/api/lesen` | `app/dienst_maskieren.py` | Eine Datei zu Text machen, und SONST NICHTS. |
| POST | `/api/entsperren` | `app/dienst_maskieren.py` | Ein PDF mit Passwort oeffnen (seit 3.5.0): zurueck kommt dasselbe |
| POST | `/api/anonymisieren` | `app/dienst_maskieren.py` |  |
| POST | `/api/dokument` | `app/dienst_maskieren.py` | Das maskierte Dokument im Format der abgelegten Datei (seit 3.0.0) |
| POST | `/api/dokument-zurueck` | `app/dienst_maskieren.py` | Eine bearbeitete Datei mit den echten Werten (seit 3.5.0): der |
| GET | `/api/fortschritt` | `app/dienst_maskieren.py` | Wie weit ist der Durchgang mit der Kennung `lauf`? |
| POST | `/api/abbruch` | `app/dienst_maskieren.py` | Einen laufenden Durchgang beenden. Die Kennung kennt nur, wer ihn |
| POST | `/api/zurueckwandeln` | `app/dienst_maskieren.py` |  |
| POST | `/api/meldung` | `app/dienst_meldung.py` |  |
| GET | `/api/zustand` | `app/dienst_system.py` | Laeuft der Server, welches Modell, welcher Labelvertrag. |
| POST | `/api/neueste` | `app/dienst_system.py` | Gibt es eine neuere Fassung? Nur auf Klick im Burgermenue. |
| GET | `/api/tags` | `app/dienst_system.py` |  |
| POST | `/v1/mask` | `app/dienst_v1.py` |  |
| POST | `/v1/analyze` | `app/dienst_v1.py` | Nur die Fundstellen, ohne maskierten Text und ohne Woerterbuch. |
| POST | `/v1/unmask` | `app/dienst_v1.py` |  |
| GET | `/v1/status` | `app/dienst_v1.py` |  |
| GET | `/v1/openapi.json` | `app/dienst_v1.py` |  |
