# Sprachdaten fuer die Texterkennung

Tesseract steckt in PyMuPDF; MASCHERA liefert nur die Sprachdaten mit
(`core/dokumente/ocr.py`). Nichts wird zur Laufzeit nachgeladen.

Quelle: https://github.com/tesseract-ocr/tessdata_fast (Commit
`87416418657359cb625c412a48b6e1d6d41c29bd` vom 1.8.2024, geholt am 12.12.2026), Lizenz Apache-2.0. Die schnellen Modelle: auf einer
Briefseite unter einer Sekunde mit allen vier Sprachen.

| Datei | SHA-256 |
|---|---|
| `deu.traineddata` | `19d219bbb6672c869d20a9636c6816a81eb9a71796cb93ebe0cb1530e2cdb22d` |
| `eng.traineddata` | `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2` |
| `fra.traineddata` | `ced037562e8c80c13122dece28dd477d399af80911a28791a66a63ac1e3445ca` |
| `ita.traineddata` | `b8f89e1e785118dac4d51ae042c029a64edb5c3ee42ef73027a6d412748d8827` |

`ocr.py` prueft die Summen beim Laden; eine veraenderte Datei schaltet die
Texterkennung ab, und gescannte Seiten werden dann gemeldet statt gelesen.
