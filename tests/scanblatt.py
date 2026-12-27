"""Gescannte Seiten fuer die Pruefungen: gerechnet, mit erfundenen Angaben."""
import pymupdf

ZEILEN = {
    "de": ["Sehr geehrter Herr Zumsteg", "Ihre Nummer lautet 756.9217.0769.85 und das ist die",
           "Nummer, die wir auf der Karte und in den Akten haben.",
           "Sonnenbergstrasse 14 in Bern ist die Adresse, die wir kennen."],
    "it": ["Gentile signora Però", "il numero della tessera 756.9217.0769.85 non cambia e resta",
           "nella banca dati per la durata del contratto con il cliente.",
           "Via della Libertà 14 a Lugano era il recapito che risulta."],
}


def blatt(sprache: str, winkel: float, stoerung: str, vermerk: int) -> bytes:
    """Ein gescanntes Blatt: die Seite als Bild, gestoert, ohne Textebene."""
    import numpy as np
    d = pymupdf.open()
    s = d.new_page()
    for k, z in enumerate(ZEILEN[sprache]):
        s.insert_text((70, 120 + 18 * k), z, fontsize=11)
    pix = s.get_pixmap(matrix=pymupdf.Matrix(200 / 72, 200 / 72).prerotate(winkel),
                       colorspace=pymupdf.csGRAY, alpha=False)
    feld = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.stride)
    feld = feld[:, :pix.width].astype(np.float32)
    if stoerung == "Schatten":
        feld = feld * np.linspace(1.0, 0.4, pix.width, dtype=np.float32)[None, :]
    elif stoerung == "blass":
        feld = 175 + feld * (60 / 255)
    bild = pymupdf.Pixmap(pymupdf.csGRAY, pix.width, pix.height,
                          feld.astype(np.uint8).tobytes(), 0)
    neu = pymupdf.open()
    seite = neu.new_page(width=pix.width * 0.36, height=pix.height * 0.36)
    seite.insert_image(seite.rect, pixmap=bild)
    seite.set_rotation(vermerk)
    return neu.tobytes()
