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


veranstaltungen = {}
fehler = []

print("MUENCHEN LIVE V15.1")
print("ZENTRALE HIGHLIGHT-RECHERCHE")
print("Zeitraum:", heute, "bis", ende)

for genre in REGELN["musikrichtungen"]:

    print()
    print("SUCHE:", genre)

    anzahl = 0

    try:
        texte = laden(genre)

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

            prueftext = f"{titel} {genre}".casefold()

            if any(
                re.search(
                    r"(?<!\w)"
                    + re.escape(wort.casefold())
                    + r"(?!\w)",
                    prueftext
                )
                for wort in REGELN["ausschlussbegriffe"]
            ):
                continue

            if REGELN["filter"]["kinderveranstaltungen_ausschliessen"]:
                if "kinder" in titel.casefold():
                    continue

            anzahl += 1

            punkte = REGELN["musikrichtungen"][genre]

            for ort in REGELN["bevorzugte_veranstaltungsorte"]:
                if ort.casefold() in location.casefold():
                    punkte += REGELN["veranstaltungsort_bonus"]
                    break

            if punkte < REGELN["mindest_punktzahl"]:
                continue

            schluessel = (
                titel.casefold(),
                str(datum),
                uhrzeit,
                location.casefold()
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
        print("FEHLER:", genre, e)
        fehler.append(genre)


highlights = sorted(
    veranstaltungen.values(),
    key=lambda x: (
        -x["punkte"],
        x["datum"],
        x["uhrzeit"]
    )
)

if REGELN["filter"]["wiederholungen_zusammenfassen"]:

    einmalig = []
    gesehen = set()

    for event in highlights:

        schluessel = (
            event["kuenstler"].casefold(),
            event["location"].casefold()
        )

        if schluessel not in gesehen:
            einmalig.append(event)
            gesehen.add(schluessel)

    highlights = einmalig

highlights = highlights[:REGELN["max_highlights"]]

highlights.sort(
    key=lambda x: (
        x["datum"],
        x["uhrzeit"]
    )
)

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
print("HIGHLIGHTS:", len(highlights))
print("FEHLERHAFTE SUCHEN:", fehler)
print("V15.1 TEST ABGESCHLOSSEN")
