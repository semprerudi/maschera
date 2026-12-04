"""Welcher Port: die Uebersteuerung von aussen, belegt, der naechste freie.

Seit 2.7.0 eine eigene Datei, vorher in `fenster.py` (Gesamtanalyse G3).
"""
from __future__ import annotations

import os
import socket
from collections.abc import Mapping


def port_uebersteuerung(umgebung: Mapping[str, str] | None = None) -> int | None:
    """`MASCHERA_PORT` — eine Uebersteuerung fuer DIESEN einen Start.

    ⚠️ Das `AppRun` versprach sie («nur als ausdrueckliche Uebersteuerung fuer
    diesen einen Start») und gab sie als `--port` an `fenster.py` weiter, das
    diese Option nicht kennt: wer die Variable setzte, bekam sofort einen
    Abbruch mit der Fehlermeldung von argparse. Eine Zusage im Kommentar
    ohne Pruefung. Jetzt liest `fenster.py` die Variable selbst.

    Gueltig ist eine ganze Zahl von 1 bis 65535; alles andere wird ignoriert
    (und gemeldet), damit ein Tippfehler nicht den Start verhindert.
    """
    roh = (os.environ if umgebung is None else umgebung).get("MASCHERA_PORT")
    if not roh:
        return None
    try:
        port = int(roh)
    except ValueError:
        port = 0
    if not 1 <= port <= 65535:
        print(f"  ⚠ MASCHERA_PORT={roh!r} ist keine Portnummer, ignoriert.")
        return None
    return port


def belegt(adresse: str, port: int) -> str | None:
    """Laesst sich dort binden? Gibt den Grund zurueck, sonst None.

    Geprueft wird BINDEN, nicht verbinden: ein Port kann von einem Dienst
    gehalten werden, der nicht antwortet, und dann scheitert der Start
    trotzdem. Gefragt ist genau das, was gleich getan wird.
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((adresse, port))
        return None
    except OSError as e:
        return str(e)


def naechster_freier(adresse: str, port: int, weite: int = 50) -> int | None:
    """Der naechste freie Port aufwaerts.

    Seit 0.9.63 nimmt `main()` ihn ohne Rueckfrage (Entscheid des Anwenders):
    der Qt-Dialog, der vorher fragte, war nur deutsch und brach unter Windows
    den Start ab, weil es dort kein Qt gibt. Sichtbar bleibt der Port in den
    Einstellungen, und die Wahl wird gesichert.

    ⚠️ Das ist nur tragbar, weil `core/einmalig.py` VORHER prueft, ob
    MASCHERA schon laeuft. Ein belegter Port heisst hier: ein ANDERES
    Programm. Ohne die Einmal-Pruefung suchte sich jeder weitere Start
    seinen eigenen Port — so gingen einmal drei Fenster auf.
    """
    # Die folgenden `weite` Ports, wie FA-061 sagt; vorher einer weniger.
    for kandidat in range(port + 1, min(port + weite + 1, 65536)):
        if belegt(adresse, kandidat) is None:
            return kandidat
    return None
