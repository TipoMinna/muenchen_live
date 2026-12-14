import json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

from konzert_recherche_v15_7 import fehlerliste
from konzert_recherche_v15_9 import highlights


DATEI = Path("konzerte_v15_test.json")

MONATE = [
    "JAN", "FEB", "MAR", "APR",
    "MAI", "JUN", "JUL", "AUG",
    "SEP", "OKT", "NOV", "DEZ"
]


def display_text(text):

    text = str(text)

    ersetzungen = {
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "Ä": "Ae",
        "Ö": "Oe",
        "Ü": "Ue",
        "ß": "ss"
    }

    for alt, neu in ersetzungen.items():
        text = text.replace(alt, neu)

    return text


def display_datum(datum, uhrzeit):

    d = datetime.fromisoformat(str(datum))

    return (
        f"{d.day:02d} "
        f"{MONATE[d.month - 1]} | "
        f"{uhrzeit}"
    )


print()
print("=" * 60)
print("MUENCHEN LIVE V15.10")
print("DISPLAY-INTEGRATION")
print("=" * 60)


if fehlerliste:

    print("RECHERCHEFEHLER:", fehlerliste)
    print("JSON bleibt unveraendert.")

    raise SystemExit(1)


if not highlights:

    print("Keine Highlights gefunden.")
    print("JSON bleibt vorerst unveraendert.")

    raise SystemExit(1)


konzerte = []

for v in highlights[:15]:

    konzert = {
        "datum": display_datum(
            v["datum"],
            v["uhrzeit"]
        ),
        "kuenstler": display_text(v["titel"]),
        "location": display_text(v["location"]),
        "genre": display_text(
            " / ".join(v["genres"])
        ).upper(),
        "info1": "",
        "info2": "",
        "preis": "Unbekannt"
    }

    konzerte.append(konzert)


daten = {
    "projekt": "MUENCHEN LIVE",
    "demo": False,
    "aktualisiert": datetime.now(
        ZoneInfo("Europe/Berlin")
    ).isoformat(timespec="seconds"),
    "konzerte": konzerte
}


temp_datei = DATEI.with_suffix(".tmp")

temp_datei.write_text(
    json.dumps(
        daten,
        ensure_ascii=False,
        indent=2
    ),
    encoding="utf-8"
)

temp_datei.replace(DATEI)


print()
print(json.dumps(
    daten,
    ensure_ascii=False,
    indent=2
))

print()
print("=" * 60)
print("GESAMTERGEBNIS V15.10")
print("=" * 60)

print("JSON-DATEI:", DATEI)
print("HIGHLIGHTS:", len(konzerte))
print("JSON ERFOLGREICH ERSTELLT")
print("V15.10 TEST ABGESCHLOSSEN")
