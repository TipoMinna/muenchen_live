import re
import urllib.request
from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

QUELLEN = {
    "Import Export": "https://import-export.cc/",
    "Muffatwerk": "https://www.muffatwerk.de/"
}

heute = datetime.now(ZoneInfo("Europe/Berlin")).date()
ende = heute + timedelta(days=30)

print("MUENCHEN LIVE V6")
print("HTML-Veranstaltungsrecherche")
print(f"Zeitraum: {heute} bis {ende}")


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
            self.ignorieren = max(0, self.ignorieren - 1)

    def handle_data(self, data):
        if self.ignorieren:
            return

        text = " ".join(data.split())

        if text:
            self.texte.append(text)


for ort, url in QUELLEN.items():

    print()
    print("=" * 50)
    print("RECHERCHE:", ort)
    print("=" * 50)

    try:
        anfrage = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0"
            }
        )

        with urllib.request.urlopen(
            anfrage, timeout=30
        ) as antwort:
            html = antwort.read().decode(
                "utf-8", errors="ignore"
            )

        parser = TextParser()
        parser.feed(html)

        texte = parser.texte

        print("Webseite geladen:", len(html))
        print("Textabschnitte:", len(texte))

        muster = (
            r"\b\d{1,2}\s*\.\s*\d{1,2}"
            r"(?:\s*\.\s*\d{2,4})?"
            r"|\b\d{4}-\d{2}-\d{2}\b"
            r"|\b\d{1,2}\.?\s*"
            r"(?:Dezember|Januar|December|January|Dez|Jan)\b"
        )

        treffer = 0

        for i, text in enumerate(texte):

            if re.search(muster, text, re.IGNORECASE):

                treffer += 1

                print()
                print("DATUMSTREFFER", treffer)

                start = max(0, i - 3)
                stopp = min(len(texte), i + 7)

                for zeile in texte[start:stopp]:
                    print(zeile[:250])

                if treffer >= 30:
                    break

        print()
        print("Datumstreffer:", treffer)

    except Exception as fehler:
        print("FEHLER:", fehler)

print()
print("TEST ABGESCHLOSSEN")
print("konzerte.json bleibt unveraendert.")
