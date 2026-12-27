# MASCHERA mit Grafikkarte unter Windows testen

Für einen Test von Hand auf einem Windows-11-PC mit eigener Grafikkarte. Dauer: rund
20 Minuten. Das Testpaket steht neben einem normalen MASCHERA und ersetzt es nicht. Es ist
nur zum Testen da, nicht für die tägliche Arbeit.

**Bitte nie ein echtes Dokument und keine echten Namen verwenden.** Für den Test genügt
ein erfundener Brief, zum Beispiel: «Sehr geehrte Frau Petra Muster, Ihr Termin am
12. März 2026 an der Bahnhofstrasse 14 in 4600 Olten ist bestätigt.»

## Installieren

1. [ ] Ist MASCHERA schon offen, beenden Sie es ganz, auch unten rechts neben der Uhr
   (Rechtsklick auf das Symbol, «Beenden»). Sonst kommt nur das alte Fenster nach vorn.
2. [ ] Entpacken Sie die ZIP-Datei und starten Sie
   `MASCHERA-…-x64-grafikkarte-test-setup.exe`. Das Testpaket ist nicht signiert: Warnt
   Windows, klicken Sie auf «Weitere Informationen» und «Trotzdem ausführen».
3. [ ] Starten Sie «MASCHERA Grafikkarte-Test» aus dem Startmenü. Notieren Sie, wie viele
   Sekunden es dauert, bis das Fenster bereit ist. Beim Start vergleicht MASCHERA die
   Grafikkarte mit dem Prozessor, das braucht etwas Zeit.

## Wer rechnet?

4. [ ] Öffnen Sie das Menü und dort «Fehler melden». Es wird nichts verschickt. Im grauen
   Kasten steht eine Zeile «Rechnet mit»:

| Zeile | Bedeutung |
|---|---|
| Grafikkarte (DirectML): gleich genau und schneller | So soll es sein |
| Prozessor: die Grafikkarte war nicht deutlich schneller | Karte gefunden, lohnt sich nicht |
| Prozessor: die Grafikkarte rechnete nicht genau gleich | Karte gefunden, zu ungenau, bleibt aus |
| Prozessor: keine nutzbare Grafikkarte oder kein passender Treiber gefunden | Bitte den Grafiktreiber aktualisieren und neu starten |
| Prozessor: die Grafikkarte ist während der Arbeit ausgefallen | MASCHERA hat auf dem Prozessor weitergerechnet |
| Prozessor: dieses Paket nutzt keine Grafikkarte | Es läuft das normale MASCHERA, zurück zu Schritt 1 |

   Darunter steht «Probe beim Start» mit den gemessenen Zeiten. Klicken Sie auf «Nur
   kopieren» und bewahren Sie den Text für die Rückmeldung auf. Er enthält keinen Text aus
   Dokumenten, keinen Pfad und keinen Rechnernamen.

## Maskieren

5. [ ] Speichern Sie den erfundenen Brief von oben als Textdatei oder Word-Datei, ziehen Sie
   sie ins Fenster und klicken Sie auf «Maskieren». Sind Name, Datum, Strasse, Postleitzahl
   und Ort ersetzt?
6. [ ] Fügen Sie den Brief zwanzigmal hintereinander ein und maskieren Sie ihn. Notieren Sie
   die Sekunden. Steigt im Task-Manager unter «Leistung» die Auslastung der Grafikkarte? (Bei
   der Karte eines der kleinen Diagramme auf «Compute» stellen, sonst zeigt es oft 0 %.)
7. [ ] Schauen Sie danach nochmals wie in Schritt 4 nach. Steht dort immer noch dasselbe?
8. [ ] Netz: Öffnen Sie im Ressourcenmonitor den Reiter «Netzwerk» und maskieren Sie noch
   einmal. Erscheint bei MASCHERA.exe eine Adresse ausser 127.0.0.1? Erwartet ist keine.

## Wenn es nicht startet oder abstürzt

Starten Sie es ohne Grafikkarte. In der PowerShell:

```powershell
$env:MASCHERA_RECHENWERK = "cpu"
& "$env:LOCALAPPDATA\Programs\MASCHERA Grafikkarte-Test\MASCHERA.exe"
```

Läuft es so, liegt es an der Grafikkarte oder ihrem Treiber. Bitte genau das melden.

## Zurückmelden

- den kopierten Text aus Schritt 4 (und aus Schritt 7, wenn er anders ist)
- Name der Grafikkarte und Fassung des Treibers (Task-Manager, «Leistung», unten rechts)
- die Sekunden aus Schritt 3 und 6
- «ok» oder eine kurze Beschreibung zu den Schritten 5, 6 und 8
- jeden Absturz: was Sie gerade getan haben

## Aufräumen

Windows-Einstellungen, «Apps», «MASCHERA Grafikkarte-Test» deinstallieren. Ein normales
MASCHERA und Ihre Einstellungen bleiben.
