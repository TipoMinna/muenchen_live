import re
import urllib.request
from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

URL = "https://www.muffatwerk.de/de/events/concert"

HEUTE = datetime.now(ZoneInfo("Europe/Berlin")).date() + timedelta(days=14)
ENDE = HEUTE + timedelta(days=13)


class MuffatParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.texte = []
        self.ignorieren = 0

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


def muffathalle_recherche(test=False):

    ergebnisse = []
    gesehen = set()

    ende = HEUTE + timedelta(days=90) if test else ENDE

    print("=" * 60)
    print("MUENCHEN LIVE V15.20")
    print("MUFFATHALLE KONZERTRECHERCHE")
    print("Zeitraum:", HEUTE, "bis", ende)
    print("=" * 60)

    anfrage = urllib.request.Request(
        URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(anfrage, timeout=30) as antwort:
        html = antwort.read().decode("utf-8", errors="ignore")

    parser = MuffatParser()
    parser.feed(html)

    texte = parser.texte

    for i, text in enumerate(texte):

        ort = re.fullmatch(
            r"Ort:\s*Muffathalle\s*[—–-]\s*(?:Mo|Di|Mi|Do|Fr|Sa|So)\s+(\d{2}\.\d{2})\.?",
            text,
            re.IGNORECASE
        )

        if not ort or i + 1 >= len(texte):
            continue

        uhrzeit = texte[i + 1]

        if not re.fullmatch(r"\d{1,2}:\d{2}", uhrzeit):
            continue

        start = i - 1

        while start >= 0 and texte[start] != "Info":
            start -= 1

        block = texte[start + 1:i]

        if "Konzert" not in block:
            continue

        if len(block) < 5:
            continue

        titel = block[0]

        jahr = None

        for j in range(len(block) - 1):
            if block[j] == ort.group(1):
                if re.fullmatch(r"\d{2}", block[j + 1]):
                    jahr = "20" + block[j + 1]
                    break

        if jahr is None:
            continue

        datum = datetime.strptime(
            ort.group(1) + "." + jahr,
            "%d.%m.%Y"
        ).date()

        if not HEUTE <= datum <= ende:
            continue

        beschreibung = " ".join(block)

        if "abgesagt" in beschreibung.casefold():
            continue

        schluessel = (
            titel.casefold(),
            str(datum),
            uhrzeit
        )

        if schluessel in gesehen:
            continue

        gesehen.add(schluessel)

        veranstaltung = {
            "titel": titel,
            "datum": str(datum),
            "uhrzeit": uhrzeit,
            "location": "Muffathalle",
            "genres": set(),
            "beschreibung": beschreibung,
            "quelle": "Muffathalle"
        }

        ergebnisse.append(veranstaltung)

    ergebnisse.sort(
        key=lambda v: (
            v["datum"],
            v["uhrzeit"],
            v["titel"]
        )
    )

    for v in ergebnisse:
        print(
            v["datum"],
            v["uhrzeit"],
            "|",
            v["titel"],
            "|",
            v["location"]
        )

    print("=" * 60)
    print("GESAMTERGEBNIS MUFFATHALLE")
    print("VERANSTALTUNGEN:", len(ergebnisse))
    print("=" * 60)

    return ergebnisse


if __name__ == "__main__":
    muffathalle_recherche(test=True)
