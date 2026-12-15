import re
import urllib.request
import urllib.parse
from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from quelle_unterfahrt import unterfahrt_recherche
from quelle_muffathalle import muffathalle_recherche

HEUTE = datetime.now(ZoneInfo("Europe/Berlin")).date() + timedelta(days=14)
ENDE = HEUTE + timedelta(days=13)

BASIS = "https://www.muenchen.de/veranstaltungen/event"

KATEGORIEN = {
    "Jazz": "28104",
    "Klassik": "27899",
    "Konzerte": "27886",
    "Pop": "27889"
}

SUCHBEGRIFFE = [
    "Ballett",
    "Ballet",
    "Tanztheater",
    "Rock",
    "Indie",
    "Indie Rock",
    "Blues",
    "Boogie-Woogie",
    "Soul",
    "Funk",
    "Swing",
    "Big Band",
    "Ska",
    "Reggae",
    "Folk",
    "Weltmusik",
    "World Music",
    "Singer-Songwriter",
    "Singer Songwriter",
    "Liedermacher",
    "Alternative",
    "Flamenco",
    "Tango",
    "Klezmer",
    "Afrobeat",
    "Rockabilly"
]

veranstaltungen = {}
fehlerliste = []


class TextParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.ignorieren = 0
        self.texte = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignorieren += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.ignorieren = max(0, self.ignorieren - 1)

    def handle_data(self, data):
        if not self.ignorieren:
            text = " ".join(data.split())
            if text:
                self.texte.append(text)


def auswerten(texte, genre):

    muster = re.compile(
        r"^(?:Mo|Di|Mi|Do|Fr|Sa|So)\.\s*"
        r"(\d{2}\.\d{2}\.\d{4})\s+"
        r"(\d{1,2}:\d{2})"
    )

    gefunden = 0

    for i, text in enumerate(texte):

        treffer = muster.match(text)

        if not treffer or i == 0:
            continue

        titel = texte[i - 1]

        datum = datetime.strptime(
            treffer.group(1), "%d.%m.%Y"
        ).date()

        uhrzeit = treffer.group(2)

        if not HEUTE <= datum <= ENDE:
            continue

        position = i + 1

        while position < len(texte):

            wert = texte[position]

            if (
                wert in ("-", "–", "Uhr")
                or re.fullmatch(
                    r"\d{1,2}:\d{2}(?:\s*Uhr)?",
                    wert
                )
            ):
                position += 1
                continue

            break

        if position >= len(texte):
            continue

        location = texte[position]

        if location.lower() in (
            "tickets", "ticket", "mehr erfahren"
        ):
            continue

        schluessel = (
            titel.casefold(),
            str(datum),
            uhrzeit,
            location.casefold()
        )

        if schluessel not in veranstaltungen:

            veranstaltungen[schluessel] = {
                "titel": titel,
                "datum": str(datum),
                "uhrzeit": uhrzeit,
                "location": location,
                "genres": set()
            }

            gefunden += 1

        veranstaltungen[schluessel]["genres"].add(genre)

    return gefunden


def suchen(suche, kategorie=None):

    parameter = {
        "search": "true",
        "field_subevent_start_date_value_1[date]": str(HEUTE),
        "field_subevent_end_date_value[date]": str(ENDE),
        "title": suche,
        "field_category_two_target_id": "",
        "field_subevent_tags_target_id": ""
    }

    if kategorie:
        parameter["title"] = ""
        parameter["field_category_one_target_id[]"] = kategorie
        parameter["field_category_two_target_id"] = (
            f"{suche} ({kategorie})"
        )

    url = BASIS + "?" + urllib.parse.urlencode(parameter)

    print()
    print("SUCHE:", suche)

    try:

        anfrage = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(
            anfrage, timeout=30
        ) as antwort:

            print("HTTP STATUS:", antwort.status)

            html = antwort.read().decode(
                "utf-8", errors="ignore"
            )

        parser = TextParser()
        parser.feed(html)

        anzahl = auswerten(parser.texte, suche)

        print("TEXTBAUSTEINE:", len(parser.texte))
        print("NEUE VERANSTALTUNGEN:", anzahl)

    except Exception as fehler:

        fehlerliste.append(f"{suche}: {fehler}")
        print("FEHLER:", fehler)


print("=" * 60)
print("MUENCHEN LIVE V15.16")
print("DIREKTE KALENDERRECHERCHE")
print("Zeitraum:", HEUTE, "bis", ENDE)
print("=" * 60)

for name, kategorie in KATEGORIEN.items():
    suchen(name, kategorie)

for name in SUCHBEGRIFFE:
    suchen(name)
# V15.18 - Unterfahrt integrieren

for v in unterfahrt_recherche():

    schluessel = (
        v["titel"].casefold(),
        v["datum"],
        v["uhrzeit"],
        v["location"].casefold()
    )

    if schluessel not in veranstaltungen:
        veranstaltungen[schluessel] = v
    else:
        veranstaltungen[schluessel]["genres"].update(
            v["genres"]
        )
# V15.21 - Muffathalle integrieren
try:
    for v in muffathalle_recherche():
        schluessel = (
            v["titel"].casefold(),
            v["datum"],
            v["uhrzeit"],
            v["location"].casefold()
        )

        if schluessel not in veranstaltungen:
            veranstaltungen[schluessel] = v
        else:
            veranstaltungen[schluessel]["genres"].update(v["genres"])
            veranstaltungen[schluessel]["beschreibung"] = v.get("beschreibung", "")

except Exception as fehler:
    print("MUFFATHALLE FEHLER:", fehler)
print()
print("=" * 60)
print("GEFUNDENE VERANSTALTUNGEN")
print("=" * 60)

ergebnisse = sorted(
    veranstaltungen.values(),
    key=lambda v: (
        v["datum"],
        v["uhrzeit"],
        v["titel"]
    )
)

for v in ergebnisse:

    genres = ", ".join(sorted(v["genres"]))

    print(
        v["datum"],
        v["uhrzeit"],
        "|", v["titel"],
        "|", v["location"],
        "|", genres
    )

print()
print("=" * 60)
print("GESAMTERGEBNIS V15.16")
print("=" * 60)

print("VERANSTALTUNGEN:", len(ergebnisse))
print("FEHLER:", fehlerliste)
print("V15.16 TEST ABGESCHLOSSEN")
