import json
import re
import urllib.request
from html.parser import HTMLParser

URL = (
    "https://www.muenchen.de/veranstaltungen/"
    "konzerte/adventsmusik-live-vom-rathausbalkon"
)


class DetailParser(HTMLParser):

    def __init__(self):
        super().__init__()

        self.text = []
        self.meta = {}
        self.json_ld = []
        self.script_type = None
        self.script_content = []
        self.title_active = False
        self.page_title = []

    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if tag == "meta":
            name = (
                attrs.get("property")
                or attrs.get("name")
            )

            if name:
                self.meta[name] = attrs.get("content", "")

        if tag == "script":
            self.script_type = attrs.get("type")
            self.script_content = []

        if tag == "title":
            self.title_active = True

    def handle_data(self, data):

        if self.script_type == "application/ld+json":
            self.script_content.append(data)

        elif self.title_active:
            self.page_title.append(data)

        elif not self.script_type:
            text = " ".join(data.split())

            if text:
                self.text.append(text)

    def handle_endtag(self, tag):

        if tag == "script":

            if self.script_type == "application/ld+json":

                inhalt = "".join(self.script_content)

                try:
                    self.json_ld.append(json.loads(inhalt))
                except Exception:
                    pass

            self.script_type = None
            self.script_content = []

        if tag == "title":
            self.title_active = False


def events_finden(obj):

    ergebnisse = []

    if isinstance(obj, dict):

        typ = obj.get("@type", [])

        if isinstance(typ, str):
            typ = [typ]

        if any(
            "Event" in eintrag
            for eintrag in typ
        ):
            ergebnisse.append(obj)

        for wert in obj.values():
            ergebnisse.extend(events_finden(wert))

    elif isinstance(obj, list):

        for eintrag in obj:
            ergebnisse.extend(events_finden(eintrag))

    return ergebnisse


print("MUENCHEN LIVE V15.3")
print("QUELLENTEST DETAILSEITE")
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
    print("SEITENTITEL")
    print(" ".join(parser.page_title))

    print()
    print("META-INFORMATIONEN")
    print("=" * 55)

    for name in [
        "description",
        "og:title",
        "og:description",
        "og:url"
    ]:

        print(name + ":", parser.meta.get(name, "NICHT GEFUNDEN"))

    print()
    print("STRUKTURIERTE VERANSTALTUNGSDATEN")
    print("=" * 55)

    events = []

    for daten in parser.json_ld:
        events.extend(events_finden(daten))

    print("JSON-LD VERANSTALTUNGEN:", len(events))

    for event in events:

        print()
        print("TITEL:", event.get("name", ""))
        print("DATUM:", event.get("startDate", ""))
        print("ENDE:", event.get("endDate", ""))
        print("BESCHREIBUNG:", event.get("description", ""))

        ort = event.get("location", {})

        if isinstance(ort, dict):
            print("ORT:", ort.get("name", ""))

        kuenstler = event.get("performer", [])

        if isinstance(kuenstler, dict):
            kuenstler = [kuenstler]

        if isinstance(kuenstler, list):

            for person in kuenstler:
                if isinstance(person, dict):
                    print(
                        "MITWIRKENDE:",
                        person.get("name", "")
                    )

    print()
    print("SICHTBARER SEITENTEXT")
    print("=" * 55)

    sichtbarer_text = " ".join(parser.text)

    print(sichtbarer_text[:7000])

    print()
    print("ERGEBNIS")
    print("=" * 55)

    print("HTML ZEICHEN:", len(html))
    print("SEITENTEXT ZEICHEN:", len(sichtbarer_text))
    print("JSON-LD BLOECKE:", len(parser.json_ld))
    print("VERANSTALTUNGEN:", len(events))

    print()
    print("QUELLENTEST DETAILSEITE ABGESCHLOSSEN")

except Exception as e:

    print("FEHLER BEIM ABRUF:", str(e))
