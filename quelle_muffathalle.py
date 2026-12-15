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


def muffathalle_test():

    print("=" * 60)
    print("MUENCHEN LIVE V15.19")
    print("MUFFATHALLE STRUKTURTEST")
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

    print("TEXTBAUSTEINE:", len(texte))

    anzahl = 0

    for i, text in enumerate(texte):

        if re.search(r"\bMuffathalle\b", text, re.IGNORECASE):

            anzahl += 1

            print()
            print("MUFFATHALLE FUNDSTELLE", anzahl)
            print("-" * 40)

            for position in range(
                max(0, i - 12),
                min(len(texte), i + 8)
            ):
                print(position, "|", texte[position])

            if anzahl >= 10:
                break

    print()
    print("FUNDSTELLEN:", anzahl)
    print("V15.19 STRUKTURTEST ABGESCHLOSSEN")


if __name__ == "__main__":
    muffathalle_test()
