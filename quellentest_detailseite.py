import json
import re
import urllib.request
from html.parser import HTMLParser

URL = (
    "https://www.muenchen.de/veranstaltungen/"
    "konzerte/adventsmusik-live-vom-rathausbalkon"
)

AUSBLENDEN = {
    "script", "style", "noscript",
    "svg", "header", "footer", "nav",
    "form", "button"
}


class DetailParser(HTMLParser):

    def __init__(self):
        super().__init__()

        self.meta = {}
        self.json_ld = []
        self.text = []
        self.stack = []
        self.script_type = None
        self.script_content = []

    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "meta":
            name = (
                attrs.get("property")
                or attrs.get("name")
            )

            if name:
                self.meta[name] = attrs.get(
                    "content", ""
                )

        if tag == "script":
            self.script_type = attrs.get("type")
            self.script_content = []

        if tag not in {
            "area", "base", "br", "col", "embed",
            "hr", "img", "input", "link", "meta",
            "param", "source", "track", "wbr"
        }:
            self.stack.append(tag)

    def handle_data(self, data):

        if self.script_type:
            if self.script_type == "application/ld+json":
                self.script_content.append(data)
            return

        if any(tag in AUSBLENDEN for tag in self.stack):
            return

        text = " ".join(data.split())

        if text:
            self.text.append(text)

    def handle_endtag(self, tag):

        if tag == "script":

            if self.script_type == "application/ld+json":

                try:
                    daten = json.loads(
                        "".join(self.script_content)
                    )

                    self.json_ld.append(daten)

                except Exception:
                    pass

            self.script_type = None
            self.script_content = []

        if tag in self.stack:
            position = len(self.stack) - 1 - self.stack[::-1].index(tag)
            self.stack = self.stack[:position]


def events_finden(obj):

    ergebnisse = []

    if isinstance(obj, dict):

        typ = obj.get("@type", [])

        if isinstance(typ, str):
            typ = [typ]

        if any(
            "Event" in eintrag
            for eintrag in typ
            if isinstance(eintrag, str)
        ):
            ergebnisse.append(obj)

        for wert in obj.values():
            ergebnisse.extend(events_finden(wert))

    elif isinstance(obj, list):

        for eintrag in obj:
            ergebnisse.extend(events_finden(eintrag))

    return ergebnisse


def beschreibung_auswerten(text):

    muster = [
        r"\b\d{1,2}\.\s*[A-Za-zÄÖÜäöü]+\s+\d{4}\b",
        r"\b\d{1,2}:\d{2}\s*Uhr\b"
    ]

    treffer = []

    for regex in muster:
        treffer.extend(
            re.findall(regex, text, re.IGNORECASE)
        )

    return list(dict.fromkeys(treffer))


print("MUENCHEN LIVE V15.3")
print("BEREINIGTER DETAILSEITEN-PARSER")
print("=" * 55)

anfrage = urllib.request.Request(
    URL,
    headers={
        "User-Agent": "Mozilla/5.0"
    }
)

try:

    with urllib.request.urlopen(
        anfrage,
        timeout=30
    ) as antwort:

        print("HTTP STATUS:", antwort.status)

        html = antwort.read().decode(
            "utf-8",
            errors="ignore"
        )

    parser = DetailParser()
    parser.feed(html)

    print()
    print("META-INFORMATIONEN")
    print("=" * 55)

    for name in [
        "description",
        "og:title",
        "og:description",
        "og:url"
    ]:

        print(
            name + ":",
            parser.meta.get(name, "NICHT GEFUNDEN")
        )

    events = []

    for daten in parser.json_ld:
        events.extend(events_finden(daten))

    print()
    print("STRUKTURIERTE VERANSTALTUNGSDATEN")
    print("=" * 55)

    for event in events:

        print()
        print("TITEL:", event.get("name", ""))
        print("START:", event.get("startDate", ""))
        print("ENDE:", event.get("endDate", ""))
        print("BESCHREIBUNG:", event.get("description", ""))

        ort = event.get("location", {})

        if isinstance(ort, dict):
            print("ORT:", ort.get("name", ""))

            adresse = ort.get("address", {})

            if isinstance(adresse, dict):
                print(
                    "ADRESSE:",
                    adresse.get("streetAddress", "")
                )

        kuenstler = event.get("performer", [])

        if isinstance(kuenstler, dict):
            kuenstler = [kuenstler]

        for person in kuenstler:
            if isinstance(person, dict):
                print(
                    "MITWIRKENDE:",
                    person.get("name", "")
                )

    sichtbarer_text = " ".join(parser.text)

    print()
    print("BEREINIGTER SEITENTEXT")
    print("=" * 55)

    print(sichtbarer_text[:7000])

    print()
    print("ZUSAETZLICHE TERMINE IN DER BESCHREIBUNG")
    print("=" * 55)

    for treffer in beschreibung_auswerten(
        sichtbarer_text
    ):
        print(treffer)

    print()
    print("ERGEBNIS")
    print("=" * 55)

    print("HTML ZEICHEN:", len(html))
    print("SEITENTEXT ZEICHEN:", len(sichtbarer_text))
    print("JSON-LD BLOECKE:", len(parser.json_ld))
    print("VERANSTALTUNGEN:", len(events))

    print()
    print("V15.3 DETAILSEITEN-TEST ABGESCHLOSSEN")

except Exception as e:

    print("FEHLER:", str(e))
