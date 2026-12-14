import re
import json
import urllib.request
from html.parser import HTMLParser
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo

QUELLEN = {
    "Import Export": "https://import-export.cc/",
    "Muffatwerk": "https://www.muffatwerk.de/"
}

heute = datetime.now(ZoneInfo("Europe/Berlin")).date()
ende = heute + timedelta(days=30)

veranstaltungen = []

print("MUENCHEN LIVE V7")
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
        heute.year, heute.year + 1
    ]

    for j in jahre:

        try:
            datum = date(j, monat, tag)

            if heute <= datum <= ende:
                return datum

        except ValueError:
            continue

    return None


def hinzufuegen(
    datum, titel, ort, uhrzeit="", kategorie=""
):

    if not datum or not titel:
        return

    eintrag = {
        "datum": datum.isoformat(),
        "uhrzeit": uhrzeit,
        "titel": titel,
        "ort": ort,
        "kategorie": kategorie
    }

    for alt in veranstaltungen:

        if (
            alt["datum"] == eintrag["datum"]
            and alt["titel"].casefold() == titel.casefold()
            and alt["ort"] == ort
        ):
            return

    veranstaltungen.append(eintrag)


def import_export(texte):

    for i, text in enumerate(texte):

        if not re.fullmatch(
            r"(?:Mo|Di|Mi|Do|Fr|Sa|So)\.?\s+"
            r"\d{1,2}\.\s*\d{1,2}\.",
            text
        ):
            continue

        datum = datum_erkennen(text)

        if not datum or i + 1 >= len(texte):
            continue

        titel = texte[i + 1]
        kategorie = texte[i - 1] if i > 0 else ""

        if kategorie not in (
            "Event", "Workshop", "Konzert", "Club"
        ):
            continue

        hinzufuegen(
            datum,
            titel,
            "Import Export",
            "",
            kategorie
        )


def muffatwerk(texte):

    for i, text in enumerate(texte):

        if not text.startswith("Ort:"):
            continue

        datum = datum_erkennen(text)

        if not datum or i == 0:
            continue

        titel = texte[i - 1]

        ort = re.split(
            r"[–—-]\s*(?:Mo|Di|Mi|Do|Fr|Sa|So)",
            text.replace("Ort:", "", 1)
        )[0].strip()

        uhrzeit = ""

        if i + 1 < len(texte):

            zeit = re.search(
                r"\b\d{1,2}:\d{2}\b",
                texte[i + 1]
            )

            if zeit:
                uhrzeit = zeit.group()

        kategorie = ""

        for vorher in texte[max(0, i - 4):i]:

            if vorher in (
                "Konzert", "Party", "Poetry Slam",
                "Theater", "Lesung", "Kabarett"
            ):
                kategorie = vorher

        hinzufuegen(
            datum,
            titel,
            ort,
            uhrzeit,
            kategorie
        )


for ort, url in QUELLEN.items():

    print()
    print("RECHERCHE:", ort)

    try:

        texte = lade_webseite(url)
        vorher = len(veranstaltungen)

        if ort == "Import Export":
            import_export(texte)

        elif ort == "Muffatwerk":
            muffatwerk(texte)

        print(
            "Neue Veranstaltungen:",
            len(veranstaltungen) - vorher
        )

    except Exception as fehler:

        print("FEHLER:", fehler)


veranstaltungen.sort(
    key=lambda x: (
        x["datum"],
        x["uhrzeit"] or "99:99",
        x["titel"]
    )
)

print()
print("=" * 50)
print("GEFUNDENE VERANSTALTUNGEN")
print("=" * 50)

for event in veranstaltungen:

    print(
        event["datum"],
        "|",
        event["uhrzeit"] or "Uhrzeit unbekannt",
        "|",
        event["titel"],
        "|",
        event["ort"],
        "|",
        event["kategorie"]
    )

print()
print("Veranstaltungen insgesamt:", len(veranstaltungen))

print()
print("JSON-VORSCHAU")

print(json.dumps(
    veranstaltungen,
    ensure_ascii=False,
    indent=2
))

print()
print("TEST ABGESCHLOSSEN")
print("Bestehende konzerte.json bleibt unveraendert.")
