import json
import re
import urllib.request
import urllib.parse
from pathlib import Path
from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

REGELN = json.loads(
    Path("highlight_regeln.json").read_text(
        encoding="utf-8"
    )
)

heute = datetime.now(ZoneInfo("Europe/Berlin")).date()
ende = heute + timedelta(
    days=REGELN["vorschau_tage"] - 1
)

BASIS = "https://www.muenchen.de/veranstaltungen/event"

KATEGORIEN = {
    "Jazz": "28104",
    "Klassik": "27899",
    "Konzerte": "27886",
    "Pop": "27889"
}

ORT_BONUS = 5
VIELFALT_ABZUG = 8

GENRE_BEGRIFFE = {
    "Ballett": [
        "ballett", "ballet"
    ],
    "Jazz": [
        "jazz", "swing", "bebop", "big band"
    ],
    "Blues": [
        "blues"
    ],
    "Soul": [
        "soul", "motown"
    ],
    "Funk": [
        "funk", "funky"
    ],
    "Indie": [
        "indie", "indierock", "indiepop"
    ],
    "Alternative": [
        "alternative"
    ],
    "Weltmusik": [
        "weltmusik", "world music", "afrobeat",
        "flamenco", "fado", "tango"
    ],
    "Singer-Songwriter": [
        "singer-songwriter", "singer songwriter"
    ],
    "Rock": [
        "rock", "rockband"
    ],
    "Klassik": [
        "klassik", "symphonie", "sinfonie",
        "kammermusik", "philharmoniker"
    ],
    "Pop": [
        "pop"
    ]
}


class TextParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.texte = []
        self.ignorieren = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignorieren += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.ignorieren = max(
                0, self.ignorieren - 1
            )

    def handle_data(self, data):
        if not self.ignorieren:
            text = " ".join(data.split())
            if text:
                self.texte.append(text)


def laden(suche):

    parameter = {
        "search": "true",
        "field_subevent_start_date_value_1[date]": str(heute),
        "field_subevent_end_date_value[date]": str(ende),
        "title": suche,
        "field_category_two_target_id": "",
        "field_subevent_tags_target_id": ""
    }

    if suche in KATEGORIEN:
        parameter["title"] = ""
        parameter["field_category_one_target_id[]"] = KATEGORIEN[suche]

    url = BASIS + "?" + urllib.parse.urlencode(parameter)

    anfrage = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(
        anfrage, timeout=30
    ) as antwort:
        html = antwort.read().decode(
            "utf-8", errors="ignore"
        )

    parser = TextParser()
    parser.feed(html)

    return parser.texte


def enthaelt(text, wort):

    return bool(
        re.search(
            r"(?<!\w)"
            + re.escape(wort.casefold())
            + r"(?!\w)",
            text.casefold()
        )
    )


def genre_erkennen(titel, suche):

    for genre, begriffe in GENRE_BEGRIFFE.items():
        for begriff in begriffe:
            if enthaelt(titel, begriff):
                return genre

    if suche in KATEGORIEN and suche != "Konzerte":
        return suche

    if suche in REGELN["musikrichtungen"]:
        if enthaelt(titel, suche):
            return suche

    return "Unbekannt"


def titel_normalisieren(titel):

    titel = titel.casefold()

    titel = re.sub(
        r"\s*/\s*\d+\.\s*abo\b.*$",
        "",
        titel
    )

    titel = re.sub(
        r"\s*[-–/]\s*abo\b.*$",
        "",
        titel
    )

    titel = re.sub(r"[^\w\s]", " ", titel)

    return " ".join(titel.split())


veranstaltungen = {}
fehler = []
unklar = set()

suchen = list(REGELN["musikrichtungen"])

if "Konzerte" not in suchen:
    suchen.append("Konzerte")

print("MUENCHEN LIVE V15.2")
print("ZENTRALE HIGHLIGHT-RECHERCHE")
print("Zeitraum:", heute, "bis", ende)

for suche in suchen:

    print()
    print("SUCHE:", suche)

    anzahl = 0

    try:
        texte = laden(suche)

        for i in range(1, len(texte)):

            treffer = re.search(
                r"(\d{2}\.\d{2}\.\d{4})\s+(\d{2}:\d{2})",
                texte[i]
            )

            if not treffer:
                continue

            titel = texte[i - 1]

            datum = datetime.strptime(
                treffer.group(1), "%d.%m.%Y"
            ).date()

            uhrzeit = treffer.group(2)

            if not heute <= datum <= ende:
                continue

            location = ""

            for j in range(
                i + 1, min(i + 8, len(texte))
            ):

                if texte[j].lower() == "tickets":
                    if j > i + 1:
                        location = texte[j - 1]
                    break

            if not location:
                continue

            if any(
                enthaelt(titel, wort)
                for wort in REGELN["ausschlussbegriffe"]
            ):
                continue

            if REGELN["filter"]["kinderveranstaltungen_ausschliessen"]:
                if "kinder" in titel.casefold():
                    continue

            genre = genre_erkennen(titel, suche)

            if genre == "Unbekannt":
                unklar.add((titel, location))
                continue

            if genre not in REGELN["musikrichtungen"]:
                continue

            anzahl += 1

            punkte = REGELN["musikrichtungen"][genre]

            for ort in REGELN["bevorzugte_veranstaltungsorte"]:
                if ort.casefold() in location.casefold():
                    punkte += ORT_BONUS
                    break

            for kuenstler in REGELN["bevorzugte_kuenstler"]:
                if kuenstler.casefold() in titel.casefold():
                    punkte += 20
                    break

            if punkte < REGELN["mindest_punktzahl"]:
                continue

            schluessel = (
                titel_normalisieren(titel),
                location.casefold(),
                str(datum),
                uhrzeit
            )

            event = {
                "datum": str(datum),
                "uhrzeit": uhrzeit,
                "kuenstler": titel,
                "location": location,
                "genre": genre,
                "punkte": punkte
            }

            bisher = veranstaltungen.get(schluessel)

            if bisher is None or punkte > bisher["punkte"]:
                veranstaltungen[schluessel] = event

        print("TREFFER VOR PUNKTEFILTER:", anzahl)

    except Exception as e:
        print("FEHLER:", suche, e)
        fehler.append(suche)


kandidaten = sorted(
    veranstaltungen.values(),
    key=lambda x: (
        -x["punkte"],
        x["datum"],
        x["uhrzeit"]
    )
)

print()
print("KANDIDATEN:", len(kandidaten))

if REGELN["filter"]["wiederholungen_zusammenfassen"]:

    einmalig = []
    gesehen = set()

    for event in kandidaten:

        schluessel = (
            titel_normalisieren(event["kuenstler"]),
            event["location"].casefold()
        )

        if schluessel not in gesehen:
            einmalig.append(event)
            gesehen.add(schluessel)

    kandidaten = einmalig

print("NACH WIEDERHOLUNGSFILTER:", len(kandidaten))

highlights = []
genre_anzahl = {}

while kandidaten and len(highlights) < REGELN["max_highlights"]:

    kandidaten.sort(
        key=lambda x: (
            -(
                x["punkte"]
                - VIELFALT_ABZUG
                * genre_anzahl.get(x["genre"], 0)
            ),
            x["datum"],
            x["uhrzeit"]
        )
    )

    event = kandidaten.pop(0)

    highlights.append(event)

    genre = event["genre"]

    genre_anzahl[genre] = (
        genre_anzahl.get(genre, 0) + 1
    )

highlights.sort(
    key=lambda x: (
        x["datum"],
        x["uhrzeit"]
    )
)

print()
print("=" * 50)
print("NICHT EINDEUTIG ERKANNTE KONZERTE")
print("=" * 50)

for titel, location in sorted(unklar):
    print(titel, "|", location)

print()
print("=" * 50)
print("AUSGEWAEHLTE HIGHLIGHTS")
print("=" * 50)

for event in highlights:

    print(
        event["datum"],
        event["uhrzeit"],
        "|", event["kuenstler"],
        "|", event["location"],
        "|", event["genre"],
        "| Punkte:", event["punkte"]
    )

print()
print("GENRE-VERTEILUNG:", genre_anzahl)
print("HIGHLIGHTS:", len(highlights))
print("FEHLERHAFTE SUCHEN:", fehler)
print("V15.2 TEST ABGESCHLOSSEN")
