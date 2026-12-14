import json
import re
import urllib.request
import urllib.parse
from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlparse

# ==========================================
# MUENCHEN LIVE V15.5
# ==========================================

REGELN = json.loads(
    open("highlight_regeln.json", encoding="utf-8").read()
)

HEUTE = datetime.now(
    ZoneInfo("Europe/Berlin")
).date()

ENDE = HEUTE + timedelta(
    days=REGELN["vorschau_tage"] - 1
)

BASIS = "https://www.muenchen.de"
SUCHE = BASIS + "/veranstaltungen/event"

MAX_DETAILS = 40
MAX_HIGHLIGHTS = 15

KATEGORIEN = {
    "Jazz": "28104",
    "Klassik": "27899",
    "Konzerte": "27886",
    "Pop": "27889"
}

SUCHBEGRIFFE = [
    "Ballett",
    "Rock",
    "Indie",
    "Blues",
    "Soul",
    "Funk",
    "Weltmusik",
    "Singer-Songwriter",
    "Alternative"
]

AUSSCHLUSS = [
    "Oper",
    "Techno",
    "Clubnacht",
    "Kinderballett"
]

GENRES = {
    "Jazz": [
        "jazz", "swing", "big band", "bebop"
    ],
    "Klassik": [
        "klassik", "klassische musik",
        "orchester", "sinfonie", "kammermusik",
        "mozart", "beethoven"
    ],
    "Pop": [
        "pop", "popmusik"
    ],
    "Rock": [
        "rock", "indie-rock", "hard rock"
    ],
    "Indie": [
        "indie", "independent"
    ],
    "Blues": [
        "blues"
    ],
    "Soul": [
        "soul"
    ],
    "Funk": [
        "funk"
    ],
    "Weltmusik": [
        "weltmusik", "world music"
    ],
    "Singer-Songwriter": [
        "singer-songwriter", "songwriter"
    ],
    "Ballett": [
        "ballett", "ballet"
    ]
}


# ==========================================
# HTML-LINKS AUSLESEN
# ==========================================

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


# ==========================================
# DETAILSEITEN AUSLESEN
# ==========================================

class DetailParser(HTMLParser):

    def __init__(self):
        super().__init__()

        self.meta = {}
        self.json_ld = []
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


# ==========================================
# JSON-LD VERANSTALTUNGEN FINDEN
# ==========================================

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


# ==========================================
# INTERNETABRUF
# ==========================================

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


# ==========================================
# VERANSTALTUNGSSUCHE
# ==========================================

detailseiten = {}

def suchen(suchbegriff, kategorie=None):

    parameter = {
        "search": "true",
        "field_subevent_start_date_value_1[date]": str(HEUTE),
        "field_subevent_end_date_value[date]": str(ENDE),
        "title": suchbegriff,
        "field_category_two_target_id": "",
        "field_subevent_tags_target_id": ""
    }

    if kategorie:

        parameter["title"] = ""
        parameter["field_category_one_target_id[]"] = kategorie

    url = SUCHE + "?" + urllib.parse.urlencode(
        parameter
    )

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
            "/veranstaltungen/event",
            "/veranstaltungen/kultur"
        ):
            continue

        if link not in detailseiten:

            detailseiten[link] = {
                "titel": titel,
                "suche": suchbegriff
            }

            neue += 1

    return neue


# ==========================================
# GENRE-ERKENNUNG
# ==========================================

def genre_erkennen(titel, beschreibung):

    text = (
        titel + " " + beschreibung
    ).casefold()

    treffer = []

    for genre, begriffe in GENRES.items():

        if any(
            wort.casefold() in text
            for wort in begriffe
        ):
            treffer.append(genre)

    return treffer


# ==========================================
# AUSSCHLUSS
# ==========================================

def ausgeschlossen(titel, beschreibung):

    text = (
        titel + " " + beschreibung
    ).casefold()

    for wort in AUSSCHLUSS:

        if re.search(
            r"(?<!\w)"
            + re.escape(wort.casefold())
            + r"(?!\w)",
            text
        ):
            return True

    if REGELN["filter"]["kinderveranstaltungen_ausschliessen"]:

        if "kinderballett" in text:
            return True

    return False


# ==========================================
# DATUM PRUEFEN
# ==========================================

def datum_pruefen(start):

    if not start:
        return None

    try:

        datum = datetime.fromisoformat(
            start.replace("Z", "+00:00")
        ).date()

        if HEUTE <= datum <= ENDE:
            return datum

    except ValueError:
        pass

    return None


# ==========================================
# HAUPTPROGRAMM
# ==========================================

print("MUENCHEN LIVE V15.5")
print("AUTOMATISCHE DETAILSEITEN-RECHERCHE")
print("Zeitraum:", HEUTE, "bis", ENDE)

fehler = []

print()
print("PHASE 1: VERANSTALTUNGSSUCHE")

for genre, kategorie in KATEGORIEN.items():

    try:

        print()
        print("SUCHE:", genre)

        print(
            "Neue Detailseiten:",
            suchen(genre, kategorie)
        )

    except Exception as e:

        print("FEHLER:", genre, e)
        fehler.append(genre)


for begriff in SUCHBEGRIFFE:

    try:

        print()
        print("SUCHBEGRIFF:", begriff)

        print(
            "Neue Detailseiten:",
            suchen(begriff)
        )

    except Exception as e:

        print("FEHLER:", begriff, e)
        fehler.append(begriff)


# ==========================================
# DETAILSEITEN AUSWERTEN
# ==========================================

print()
print("=" * 55)
print("PHASE 2: DETAILSEITEN")
print("=" * 55)

veranstaltungen = {}
untersucht = 0

for nummer, (url, info) in enumerate(
    list(detailseiten.items())[:MAX_DETAILS],
    start=1
):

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

            titel = event.get(
                "name",
                info["titel"]
            )

            beschreibung = (
                event.get("description")
                or parser.meta.get("description", "")
            )

            if ausgeschlossen(titel, beschreibung):
                continue

            datum = datum_pruefen(
                event.get("startDate", "")
            )

            if datum is None:
                continue

            start = event.get("startDate", "")

            try:

                zeit = datetime.fromisoformat(
                    start.replace("Z", "+00:00")
                ).strftime("%H:%M")

            except ValueError:

                zeit = ""

            ort = event.get("location", {})

            if isinstance(ort, list):
                ort = ort[0] if ort else {}

            if not isinstance(ort, dict):
                ort = {}

            location = ort.get("name", "")

            kuenstler = event.get(
                "performer", []
            )

            if isinstance(kuenstler, dict):
                kuenstler = [kuenstler]

            mitwirkende = [
                p.get("name", "")
                for p in kuenstler
                if isinstance(p, dict)
            ]

            genres = genre_erkennen(
                titel,
                beschreibung
            )

            if not genres:
                genres = [info["suche"]]

            punkte = 0

            for genre in genres:

                punkte += REGELN[
                    "musikrichtungen"
                ].get(genre, 0)

            for bevorzugt in REGELN[
                "bevorzugte_veranstaltungsorte"
            ]:

                if bevorzugt.casefold() in location.casefold():

                    punkte += REGELN[
                        "veranstaltungsort_bonus"
                    ]

                    break

            if punkte < REGELN["mindest_punktzahl"]:
                continue

            schluessel = (
                titel.casefold(),
                str(datum),
                zeit,
                location.casefold()
            )

            veranstaltungen[schluessel] = {
                "datum": str(datum),
                "uhrzeit": zeit,
                "kuenstler": titel,
                "mitwirkende": mitwirkende,
                "location": location,
                "beschreibung": beschreibung,
                "genre": ", ".join(genres),
                "punkte": punkte,
                "url": url
            }

        untersucht += 1

        print(
            nummer,
            "OK:",
            info["titel"]
        )

    except Exception as e:

        print(
            nummer,
            "FEHLER:",
            url,
            e
        )

        fehler.append(url)


# ==========================================
# HIGHLIGHTS AUSWAEHLEN
# ==========================================

highlights = sorted(
    veranstaltungen.values(),
    key=lambda x: (
        -x["punkte"],
        x["datum"],
        x["uhrzeit"]
    )
)

highlights = highlights[:MAX_HIGHLIGHTS]

highlights.sort(
    key=lambda x: (
        x["datum"],
        x["uhrzeit"]
    )
)


# ==========================================
# AUSGABE
# ==========================================

print()
print("=" * 55)
print("AUSGEWAEHLTE HIGHLIGHTS")
print("=" * 55)

for event in highlights:

    print()
    print(
        event["datum"],
        event["uhrzeit"],
        "|",
        event["kuenstler"],
        "|",
        event["location"],
        "|",
        event["genre"],
        "| Punkte:",
        event["punkte"]
    )

    if event["mitwirkende"]:
        print(
            "MITWIRKENDE:",
            ", ".join(event["mitwirkende"])
        )

print()
print("=" * 55)
print("GESAMTERGEBNIS V15.5")
print("=" * 55)

print("Gefundene Detailseiten:", len(detailseiten))
print("Untersuchte Detailseiten:", untersucht)
print("Veranstaltungen:", len(veranstaltungen))
print("Highlights:", len(highlights))
print("Fehler:", len(fehler))

print()
print("V15.5 TEST ABGESCHLOSSEN")
