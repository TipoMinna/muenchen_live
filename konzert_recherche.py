import re
import json
import urllib.request
from pathlib import Path
from html.parser import HTMLParser
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo

QUELLEN = {
    "Import Export": "https://import-export.cc/",
    "Muffatwerk": "https://www.muffatwerk.de/",
    "Rote Sonne": "https://rote-sonne.com/",
    "Unterfahrt": "https://www.unterfahrt.de/"
}

DATEI = Path("konzerte.json")

jetzt = datetime.now(ZoneInfo("Europe/Berlin"))
heute = jetzt.date()
ende = heute + timedelta(days=30)

MONATE = [
    "JAN", "FEB", "MAR", "APR",
    "MAI", "JUN", "JUL", "AUG",
    "SEP", "OKT", "NOV", "DEZ"
]

veranstaltungen = []
fehler_quellen = []

print("MUENCHEN LIVE V12")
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
            self.ignorieren = max(
                0, self.ignorieren - 1
            )

    def handle_data(self, data):
        if self.ignorieren:
            return

        text = " ".join(data.split())

        if text:
            self.texte.append(text)


def lade_webseite(url):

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


def datum_erkennen(text):

    treffer = re.search(
        r"(\d{1,2})\.\s*(\d{1,2})\.(?:\s*(\d{4}))?",
        text
    )

    if not treffer:
        return None

    tag = int(treffer.group(1))
    monat = int(treffer.group(2))
    jahr = treffer.group(3)

    jahre = [int(jahr)] if jahr else [
