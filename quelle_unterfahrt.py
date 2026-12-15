import re
import urllib.request
from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

URL = "https://www.unterfahrt.de/programm.php"

HEUTE = datetime.now(
    ZoneInfo("Europe/Berlin")
).date() + timedelta(days=14)

ENDE = HEUTE + timedelta(days=13)


class UnterfahrtParser(HTMLParser):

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


def unterfahrt_recherche():

    ergebnisse = []
    gesehen = set()

    print("=" * 60)
    print("MUENCHEN LIVE V15.17")
    print("JAZZCLUB UNTERFAHRT")
    print("Zeitraum:", HEUTE, "bis", ENDE)
    print("=" * 60)

    try:
        anfrage = urllib.request.Request(
            URL,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urllib.request.urlopen(
            anfrage, timeout=30
        ) as antwort:
            html = antwort.read().decode(
                "utf-8", errors="ignore"
            )

        parser = UnterfahrtParser()
        parser.feed(html)

        texte = parser.texte

        datums_muster = re.compile(
            r"^(\d{2})•(\d{2})•(\d{2})$"
        )

        zeit_muster = re.compile(
            r"^(\d{1,2})•+(\d{2})$"
        )

        for i, text in enumerate(texte):

            treffer = datums_muster.fullmatch(text)

            if not treffer or i == 0:
                continue

            if i + 1 >= len(texte):
                continue

            zeit = zeit_muster.fullmatch(
                texte[i + 1]
            )

            if not zeit:
                continue

            tag, monat, jahr = treffer.groups()

            datum = datetime.strptime(
                f"{tag}.{monat}.20{jahr}",
                "%d.%m.%Y"
            ).date()

            if not HEUTE <= datum <= ENDE:
                continue

            titel = texte[i - 1].strip()

            if not titel:
                continue

            ausschluesse = [
                "jam session",
                "christmas jam",
                "techno",
                "workshop",
                "abgesagt"
            ]

            if any(
                begriff in titel.casefold()
                for begriff in ausschluesse
            ):
                print("AUSGESCHLOSSEN:", titel)
                continue

            uhrzeit = (
                f"{int(zeit.group(1)):02d}:"
                f"{zeit.group(2)}"
            )

            schluessel = (
                titel.casefold(),
                str(datum),
                uhrzeit
            )

            if schluessel in gesehen:
                continue

            gesehen.add(schluessel)

            genre = "Jazz"

            if "blues" in titel.casefold():
                genre = "Blues"

            veranstaltung = {
                "titel": titel,
                "datum": str(datum),
                "uhrzeit": uhrzeit,
                "location": "Unterfahrt",
                "genres": {genre},
                "quelle": "Unterfahrt"
            }

            ergebnisse.append(veranstaltung)

            print(
                datum,
                uhrzeit,
                "|", titel,
                "|", genre
            )

    except Exception as fehler:
        print("UNTERFAHRT FEHLER:", fehler)

    ergebnisse.sort(
        key=lambda v: (
            v["datum"],
            v["uhrzeit"],
            v["titel"]
        )
    )

    print("=" * 60)
    print("GESAMTERGEBNIS UNTERFAHRT")
    print("VERANSTALTUNGEN:", len(ergebnisse))
    print("=" * 60)

    return ergebnisse


if __name__ == "__main__":
    unterfahrt_recherche()
