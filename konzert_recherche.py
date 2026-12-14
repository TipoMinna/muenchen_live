import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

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

if __name__ == "__main__":
    main()
