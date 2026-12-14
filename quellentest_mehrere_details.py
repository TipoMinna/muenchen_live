import json
import urllib.request
import urllib.parse
from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlparse

BASIS = "https://www.muenchen.de"
SUCHE = BASIS + "/veranstaltungen/event"

heute = datetime.now(
    ZoneInfo("Europe/Berlin")
).date()

ende = heute + timedelta(days=6)

KATEGORIEN = {
    "Jazz": "28104",
    "Klassik": "27899",
    "Konzerte": "27886",
    "Pop": "27889"
}

MAX_DETAILS = 10


class LinkParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.links = []
        self.aktuell = None

    def handle_starttag(self, tag, attrs):

        if tag == "a":
            attrs = dict(attrs)

            self.aktuell = {
                "url": attrs.get("href", ""),
                "text": []
            }

    def handle_data(self, data):

        if self.aktuell:
            self.aktuell["text"].append(data)

    def handle_endtag(self, tag):

        if tag == "a" and self.aktuell:

            titel = " ".join(
                " ".join(
                    self.aktuell["text"]
                ).split()
            )

            url = urljoin(
                BASIS,
                self.aktuell["url"]
            )

            if titel:
                self.links.append((titel, url))

            self.aktuell = None


class DetailParser(HTMLParser):

    def __init__(self):
        super().__init__()

        self.meta = {}
        self.json_ld = []
        self.text = []
        self.stack = []
        self.script_type = None
        self.script_content = []

        self.ausblenden = {
            "script", "style", "noscript",
            "svg", "header", "footer",
            "nav", "form", "button"
        }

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
            "area", "base", "br", "col",
            "embed", "hr", "img", "input",
            "link", "meta", "param",
            "source", "track", "wbr"
        }:
            self.stack.append(tag)

    def handle_data(self, data):

        if self.script_type:

            if self.script_type == "application/ld+json":
                self.script_content.append(data)

            return

        if any(
            tag in self.ausblenden
            for tag in self.stack
        ):
            return

        text = " ".join(data.split())

        if text:
            self.text.append(text)

    def handle_endtag(self, tag):

        if tag == "script":

            if self.script_type == "application/ld+json":

                try:
                    self.json_ld.append(
                        json.loads(
                            "".join(self.script_content)
                        )
                    )
                except Exception:
                    pass

            self.script_type = None
            self.script_content = []

        if tag in self.stack:

            position = (
                len(self.stack) - 1
                - self.stack[::-1].index(tag)
            )

            self.stack = self.stack[:position]


def events_finden(obj):

    ergebnisse = []

    if isinstance(obj, dict):

        typ = obj.get("@type", [])

        if isinstance(typ, str):
            typ = [typ]

        if any(
            "Event" in x
            for x in typ
            if isinstance(x, str)
        ):
            ergebnisse.append(obj)

        for wert in obj.values():
            ergebnisse.extend(
                events_finden(wert)
            )

    elif isinstance(obj, list):

        for eintrag in obj:
            ergebnisse.extend(
                events_finden(eintrag)
            )

    return ergebnisse


def abrufen(url):

    anfrage = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0"
        }
    )

    with urllib.request.urlopen(
        anfrage,
        timeout=30
    ) as antwort:

        return antwort.read().decode(
            "utf-8",
            errors="ignore"
        )


print("MUENCHEN LIVE V15.4")
print("MEHRFACHRECHERCHE")
print("=" * 55)

print("Zeitraum:", heute, "bis", ende)

detailseiten = {}

# 1. Veranstaltungssuche

for genre, kategorie in KATEGORIEN.items():

    print()
    print("SUCHE:", genre)

    parameter = {
        "search": "true",
        "field_subevent_start_date_value_1[date]": str(heute),
        "field_subevent_end_date_value[date]": str(ende),
        "field_category_one_target_id[]": kategorie,
        "title": "",
        "field_category_two_target_id": "",
        "field_subevent_tags_target_id": ""
    }

    url = SUCHE + "?" + urllib.parse.urlencode(
        parameter
    )

    try:

        html = abrufen(url)

        parser = LinkParser()
        parser.feed(html)

        neue = 0

        for titel, link in parser.links:

            pfad = urlparse(link).path.rstrip("/")

            if "/veranstaltungen/" not in pfad:
                continue

            if pfad in (
                "/veranstaltungen",
                "/veranstaltungen/event"
            ):
                continue

            if link not in detailseiten:

                detailseiten[link] = {
                    "titel": titel,
                    "genre": genre
                }

                neue += 1

        print("Neue Detailseiten:", neue)

    except Exception as e:

        print("FEHLER:", genre, e)


print()
print("=" * 55)
print("GEFUNDENE DETAILSEITEN")
print("=" * 55)

print("Gesamt:", len(detailseiten))

# 2. Maximal zehn Detailseiten untersuchen

ergebnisse = []

for nummer, (url, info) in enumerate(
    list(detailseiten.items())[:MAX_DETAILS],
    start=1
):

    print()
    print("DETAILSEITE:", nummer)
    print("URL:", url)

    try:

        html = abrufen(url)

        parser = DetailParser()
        parser.feed(html)

        events = []

        for daten in parser.json_ld:
            events.extend(
                events_finden(daten)
            )

        for event in events:

            ort = event.get("location", {})

            if isinstance(ort, list):
                ort = ort[0] if ort else {}

            if not isinstance(ort, dict):
                ort = {}

            performer = event.get("performer", [])

            if isinstance(performer, dict):
                performer = [performer]

            kuenstler = []

            for person in performer:

                if isinstance(person, dict):
                    kuenstler.append(
                        person.get("name", "")
                    )

            beschreibung = (
                event.get("description")
                or parser.meta.get("description", "")
            )

            ergebnis = {
                "titel": event.get("name", info["titel"]),
                "start": event.get("startDate", ""),
                "ende": event.get("endDate", ""),
                "ort": ort.get("name", ""),
                "genre_suche": info["genre"],
                "kuenstler": kuenstler,
                "beschreibung": beschreibung,
                "url": url
            }

            ergebnisse.append(ergebnis)

            print("TITEL:", ergebnis["titel"])
            print("START:", ergebnis["start"])
            print("ORT:", ergebnis["ort"])
            print("MITWIRKENDE:", kuenstler)
            print("BESCHREIBUNG:", beschreibung[:400])

        if not events:

            print("KEINE JSON-LD-VERANSTALTUNG")

            print(
                "META:",
                parser.meta.get("description", "")
            )

    except Exception as e:

        print("FEHLER BEIM ABRUF:", e)


# 3. Zusammenfassung

print()
print("=" * 55)
print("GESAMTERGEBNIS V15.4")
print("=" * 55)

print("Gefundene Detailseiten:", len(detailseiten))
print("Untersuchte Detailseiten:", min(
    len(detailseiten), MAX_DETAILS
))
print("JSON-LD Veranstaltungen:", len(ergebnisse))

print()
print("GENRE-VERTEILUNG:")

verteilung = {}

for event in ergebnisse:

    genre = event["genre_suche"]

    verteilung[genre] = (
        verteilung.get(genre, 0) + 1
    )

print(verteilung)

print()
print("V15.4 MEHRFACHRECHERCHE ABGESCHLOSSEN")
