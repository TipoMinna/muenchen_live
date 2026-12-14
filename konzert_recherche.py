import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.request import Request, urlopen

VERANSTALTUNGSORTE = [
    "Rote Sonne",
    "Import Export",
    "Muenchner Kammerspiele",
    "Residenztheater",
    "Villa Stuck",
    "Muffathalle",
    "Ampere",
    "Gasteig HP8",
    "Volkstheater",
    "Milla Club",
    "Substanz",
    "Amerikahaus",
    "Unter Deck",
    "Jazzbar Vogler",
    "Bayerischer Hof",
    "Mr. B's",
    "Bar Gabanyi",
    "Nationaltheater",
    "Unterfahrt"
]

QUELLEN = {
    "Import Export": "https://import-export.cc/",
    "Milla Club": "https://www.milla-club.de/",
    "Muffathalle und Ampere": "https://www.muffatwerk.de/"
}


def online_recherche():
    print("\nONLINE-RECHERCHE")
    erfolgreich = 0

    for name, url in QUELLEN.items():
        try:
            request = Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urlopen(request, timeout=30) as response:
                html = response.read()

            print(f"{name}: Erreichbar")
            print(f"Geladene Daten: {len(html)} Bytes")
            erfolgreich += 1

        except Exception as fehler:
            print(f"{name}: Fehler - {fehler}")

    print(f"\nErreichbare Quellen: {erfolgreich}/{len(QUELLEN)}")

    if erfolgreich == 0:
        raise RuntimeError("Keine Veranstaltungsquelle erreichbar")


def main():
    heute = datetime.now(ZoneInfo("Europe/Berlin")).date()
    ende = heute + timedelta(days=30)

    print("MUENCHEN LIVE V4")
    print("Persoenlicher Konzert- und Kulturradar")
    print(f"Zeitraum: {heute} bis {ende}")
    print(f"Veranstaltungsorte: {len(VERANSTALTUNGSORTE)}")

    for ort in VERANSTALTUNGSORTE:
        print(f" - {ort}")

    datei = Path("konzerte.json")

    with datei.open(encoding="utf-8") as f:
        daten = json.load(f)

    print("Vorhandene Konzertdatei erfolgreich gelesen.")
    print("Vorbereitung abgeschlossen.")

    online_recherche()


if __name__ == "__main__":
    main()
