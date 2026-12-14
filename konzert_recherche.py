import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from urllib.request import Request, urlopen
from html import unescape

QUELLEN = {
    "Import Export": "https://import-export.cc/",
    "Muffatwerk": "https://www.muffatwerk.de/"
}

HEUTE = datetime.now(ZoneInfo("Europe/Berlin")).date()
ENDE = HEUTE + timedelta(days=30)


def finde_events(objekt):
    if isinstance(objekt, list):
        for eintrag in objekt:
            yield from finde_events(eintrag)

    elif isinstance(objekt, dict):
        typ = objekt.get("@type", [])
        if isinstance(typ, str):
            typ = [typ]

        if any(t.endswith("Event") for t in typ):
            yield objekt

        for wert in objekt.values():
            if isinstance(wert, (dict, list)):
                yield from finde_events(wert)


def online_recherche():
    ergebnisse = []
    gesehen = set()

    for name, url in QUELLEN.items():
        print(f"\nRECHERCHE: {name}")

        try:
            request = Request(
                url,
                headers={"User-Agent": "Mozilla/5.0"}
            )

            with urlopen(request, timeout=30) as response:
                html = response.read().decode(
                    "utf-8", errors="replace"
                )

            print(f"Webseite geladen: {len(html)} Zeichen")

            bloecke = re.findall(
                r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
                html,
                re.DOTALL | re.IGNORECASE
            )

            print(f"Strukturierte Datenbloecke: {len(bloecke)}")

            anzahl = 0

            for block in bloecke:
                try:
                    daten = json.loads(block)
                except json.JSONDecodeError:
                    continue

                for event in finde_events(daten):
                    titel = event.get("name", "")
                    start = event.get("startDate", "")

                    if not titel or not start:
                        continue

                    try:
                        datum = datetime.fromisoformat(
                            start.replace("Z", "+00:00")
                        ).date()
                    except (ValueError, AttributeError):
                        continue

                    if not HEUTE <= datum <= ENDE:
                        continue

                    schluessel = (titel, start, name)

                    if schluessel in gesehen:
                        continue

                    gesehen.add(schluessel)

                    ergebnisse.append({
                        "titel": unescape(titel),
                        "datum": start,
                        "ort": name,
                        "link": event.get("url", url)
                    })

                    anzahl += 1
                    print(f"{datum}: {titel}")

            print(f"Gefundene Veranstaltungen: {anzahl}")

        except Exception as fehler:
            print(f"Fehler: {fehler}")

    return ergebnisse


def main():
    print("MUENCHEN LIVE V5")
    print(f"Zeitraum: {HEUTE} bis {ENDE}")

    ergebnisse = online_recherche()

    ergebnisse.sort(key=lambda e: e["datum"])

    print("\nRECHERCHEERGEBNIS")
    print(f"Veranstaltungen insgesamt: {len(ergebnisse)}")

    print(json.dumps(
        ergebnisse,
        ensure_ascii=False,
        indent=2
    ))

    print("\nTest abgeschlossen.")
    print("Bestehende Konzertdatei bleibt unveraendert.")


if __name__ == "__main__":
    main()
