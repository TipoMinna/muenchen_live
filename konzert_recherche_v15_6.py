import json
import re
import urllib.request
import urllib.parse

from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import urljoin, urlparse


# ==========================================
# MUENCHEN LIVE V15.6
# ==========================================

with open("highlight_regeln.json", encoding="utf-8") as f:
    REGELN = json.load(f)

HEUTE = datetime.now(
    ZoneInfo("Europe/Berlin")
).date()

ENDE = HEUTE + timedelta(
    days=REGELN["vorschau_tage"] - 1
)

BASIS = "https://www.muenchen.de"
SUCHE = BASIS + "/veranstaltungen/event"

MAX_DETAILS = 60
MAX_HIGHLIGHTS = REGELN["max_highlights"]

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

MUSIK = REGELN["musikrichtungen"]

AUSSCHLUSS = [
    x.casefold()
    for x in REGELN["ausschlussbegriffe"]
]


# ==========================================
# HTML-LINKS
# ==========================================

class LinkParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.links = []
        self.aktuell = None
        self.gesehene_urls = set()

    def handle_starttag(self, tag, attrs):

        if tag == "a" and self.aktuell is None:

            attrs = dict(attrs)

            href = attrs.get("href", "")

            if not href:
                return

            url = urljoin(BASIS, href)

            self.aktuell = {
                "url": url,
                "text": []
            }

    def handle_data(self, data):

        if self.aktuell is not None:
            self.aktuell["text"].append(data)

    def handle_endtag(self, tag):

        if tag == "a" and self.aktuell is not None:

            titel = " ".join(
                " ".join(self.aktuell["text"]).split()
            )

            url = self.aktuell["url"]

            # Nur echte Münchner Veranstaltungsseiten
            if (
                "muenchen.de/veranstaltungen/" in url
                and titel
            ):

                pfad = url.split("?")[0].rstrip("/")

                # Kategorieübersichten ausschließen
                if pfad.count("/") >= 4:

                    if url not in self.gesehene_urls:

                        self.links.append((titel, url))
                        self.gesehene_urls.add(url)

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
                " ".join(self.aktuell["text"]).split()
            )

            url = urljoin(
                BASIS,
                self.aktuell["url"]
            )

            if titel:
                self.links.append((titel, url))

            self.aktuell = None


# ==========================================
# JSON-LD DETAILPARSER
# ==========================================

class DetailParser(HTMLParser):

    def __init__(self):
        super().__init__()

        self.json_ld = []
        self.script_type = None
        self.script_content = []

    def handle_starttag(self, tag, attrs):

        if tag == "script":

            attrs = dict(attrs)

            self.script_type = attrs.get("type", "")
            self.script_content = []

    def handle_data(self, data):

        if self.script_type == "application/ld+json":
            self.script_content.append(data)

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
# JSON-LD VERANSTALTUNGEN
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
# TEXTNORMALISIERUNG
# ==========================================

def normalisieren(text):

    text = str(text or "").casefold()

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text


def wort_finden(text, wort):

    return bool(
        re.search(
            r"(?<!\w)"
            + re.escape(normalisieren(wort))
            + r"(?!\w)",
            normalisieren(text)
        )
    )


# ==========================================
# GENRE-ERKENNUNG
# ==========================================

def genre_erkennen(titel, beschreibung):

    text = normalisieren(titel + " " + beschreibung)
    treffer = []

    genre_begriffe = {
        "Ballett": ["ballett", "ballet"],
        "Jazz": ["jazz", "swing", "big band", "bebop"],
        "Klassik": [
            "klassik", "klassische musik", "orchester",
            "sinfonie", "kammermusik", "mozart",
            "beethoven", "adventsmusik"
        ],
        "Blues": ["blues"],
        "Soul": ["soul"],
        "Funk": ["funk"],
        "Indie": ["indie", "independent"],
        "Alternative": ["alternative"],
        "Weltmusik": ["weltmusik", "world music"],
        "Rock": ["rock", "hard rock"],
        "Singer-Songwriter": ["singer-songwriter", "songwriter"],
        "Pop": ["pop", "popmusik"]
    }

    for genre, begriffe in genre_begriffe.items():

        if genre not in MUSIK:
            continue

        if any(wort_finden(text, wort) for wort in begriffe):
            treffer.append(genre)

    if "night of the proms" in text:

        for genre in ["Klassik", "Pop"]:
            if genre in MUSIK and genre not in treffer:
                treffer.append(genre)

    if "pur" in text.split():

        if "Pop" in MUSIK and "Pop" not in treffer:
            treffer.append("Pop")

    return treffer


# ==========================================
# AUSSCHLUSSFILTER
# ==========================================

def ausgeschlossen(titel, beschreibung):

    text = normalisieren(
        titel + " " + beschreibung
    )

    for wort in AUSSCHLUSS:

        if wort_finden(text, wort):
            return True

    if (
        REGELN["filter"]["kinderveranstaltungen_ausschliessen"]
        and "kinder" in text
    ):
        return True

    return False


# ==========================================
# HIGHLIGHT-BONUS
# ==========================================

BONUS_BEGRIFFE = {

    "redaktionelle_empfehlung": [
        "redaktionelle empfehlung",
        "unsere empfehlung",
        "redaktioneller tipp"
    ],

    "international_bekannter_kuenstler": [
        "international bekannt",
        "weltbekannt",
        "international gefeiert"
    ],

    "premiere": [
        "premiere",
        "uraufführung",
        "erstaufführung"
    ],

    "gastspiel": [
        "gastspiel"
    ],

    "besonderes_konzertprogramm": [
        "sonderkonzert",
        "besonderes konzertprogramm",
        "exklusives konzertprogramm"
    ]
}


def bonus_berechnen(text):

    bonus = 0

    regeln = REGELN.get(
        "highlight_bonus", {}
    )

    for regel, begriffe in BONUS_BEGRIFFE.items():

        if any(
            wort_finden(text, wort)
            for wort in begriffe
        ):

            bonus += regeln.get(regel, 0)

    return bonus


# ==========================================
# DATUM UND UHRZEIT
# ==========================================

def datum_auswerten(start):

    if not start:
        return None, ""

    try:

        zeitpunkt = datetime.fromisoformat(
            start.replace("Z", "+00:00")
        )

        if zeitpunkt.tzinfo:

            zeitpunkt = zeitpunkt.astimezone(
                ZoneInfo("Europe/Berlin")
            )

        datum = zeitpunkt.date()

        if not HEUTE <= datum <= ENDE:
            return None, ""

        return datum, zeitpunkt.strftime("%H:%M")

    except ValueError:

        return None, ""


# ==========================================
# VERANSTALTUNGSSUCHE
# ==========================================

detailseiten = {}


def suchen(suchbegriff, kategorie=None):

    parameter = {

        "search": "true",

        "field_subevent_start_date_value_1[date]":
            str(HEUTE),

        "field_subevent_end_date_value[date]":
            str(ENDE),

        "title": suchbegriff,

        "field_category_two_target_id": "",

        "field_subevent_tags_target_id": ""
    }

    if kategorie:
        parameter["title"] = ""
        parameter["field_category_one_target_id[]"] = kategorie
        parameter["field_category_two_target_id"] = (
            f"{suchbegriff} ({kategorie})"
        )

    url = SUCHE + "?" + urllib.parse.urlencode(
        parameter
    )

    html = abrufen(url)

    parser = LinkParser()
    parser.feed(html)
    print("\n--- ERKANNTE VERANSTALTUNGSLINKS ---")

    for titel, link in parser.links:
        if "/veranstaltungen/" in urlparse(link).path:
            print(titel, "|", link)

    print("--- ENDE LINKS ---\n")
    print("GEFUNDENE LINKS:", len(parser.links))

    kandidaten = [
        (titel, link)
        for titel, link in parser.links
        if "/veranstaltungen/" in urlparse(link).path
    ]

    bekannt = [
        link
        for titel, link in kandidaten
        if link in detailseiten
    ]

    print("DETAILSEITEN-KANDIDATEN:", len(kandidaten))
    print("BEREITS BEKANNT:", len(bekannt))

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
# DETAILSEITEN AUSWERTEN
# ==========================================

veranstaltungen = {}
fehler = []

print("MUENCHEN LIVE V15.6")
print("INTELLIGENTE HIGHLIGHT-RECHERCHE")
print("Zeitraum:", HEUTE, "bis", ENDE)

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
# DETAILSEITEN ABRUFEN
# ==========================================

print()
print("=" * 55)
print("PHASE 2: DETAILSEITEN")
print("=" * 55)

untersucht = 0
json_events = 0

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

        untersucht += 1
        json_events += len(events)

        print()
        print("DETAILSEITE:", nummer)
        print("TITEL:", info["titel"])
        print("JSON-LD EVENTS:", len(events))
        for event in events:
            print("DEBUG TITEL:", event.get("name"))
            print("DEBUG DATUM:", event.get("startDate"))
            print("DEBUG BESCHREIBUNG:", event.get("description"))
            print("DEBUG KÜNSTLER:", event.get("performer"))
            print("DEBUG TYP:", event.get("@type"))

            titel = event.get(
                "name",
                info["titel"]
            )

            beschreibung = event.get(
                "description",
                ""
            )

            text = titel + " " + beschreibung

            if ausgeschlossen(titel, beschreibung):
                continue

            datum, uhrzeit = datum_auswerten(
                event.get("startDate", "")
            )

            if datum is None:
                continue

            genres = genre_erkennen(
                titel,
                beschreibung
            )

            punkte = sum(
                MUSIK.get(genre, 0)
                for genre in genres
            )

            bonus = bonus_berechnen(text)

            punkte += bonus

            ort = event.get(
                "location",
                {}
            )

            if isinstance(ort, list):
                ort = ort[0] if ort else {}

            if not isinstance(ort, dict):
                ort = {}

            location = ort.get("name", "")

            for bevorzugt in REGELN[
                "bevorzugte_veranstaltungsorte"
            ]:

                if wort_finden(location, bevorzugt):

                    punkte += REGELN[
                        "veranstaltungsort_bonus"
                    ]

                    break

            genre_anzeige = (
                ", ".join(genres)
                if genres
                else "Noch nicht klassifiziert"
            )

            if punkte < REGELN["mindest_punktzahl"]:
                continue

            schluessel = (
                titel.casefold(),
                str(datum),
                uhrzeit,
                location.casefold()
            )

            veranstaltungen[schluessel] = {

                "datum": str(datum),

                "uhrzeit": uhrzeit,

                "kuenstler": titel,

                "location": location,

                "genre": genre_anzeige,

                "punkte": punkte,

                "bonus": bonus,

                "url": url
            }

            print(
                "TREFFER:",
                titel,
                "|",
                genre_anzeige,
                "| Punkte:",
                punkte
            )

    except Exception as e:

        print("FEHLER:", url, e)
        fehler.append(url)


# ==========================================
# DUBLETTEN ENTFERNEN
# ==========================================

highlights = sorted(
    veranstaltungen.values(),
    key=lambda x: (
        -x["punkte"],
        x["datum"],
        x["uhrzeit"]
    )
)

if REGELN["filter"]["wiederholungen_zusammenfassen"]:

    einmalig = []
    gesehen = set()

    for event in highlights:

        schluessel = (
            event["kuenstler"].casefold(),
            event["location"].casefold()
        )

        if schluessel not in gesehen:

            einmalig.append(event)
            gesehen.add(schluessel)

    highlights = einmalig


# ==========================================
# MAXIMAL 15 HIGHLIGHTS
# ==========================================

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

    print("DETAIL:", event["url"])


# ==========================================
# GENRE-VERTEILUNG
# ==========================================

verteilung = {}

for event in highlights:

    genre = event["genre"]

    verteilung[genre] = (
        verteilung.get(genre, 0) + 1
    )


print()
print("=" * 55)
print("GESAMTERGEBNIS V15.6")
print("=" * 55)

print("Gefundene Detailseiten:", len(detailseiten))
print("Untersuchte Detailseiten:", untersucht)
print("JSON-LD Veranstaltungen:", json_events)
print("Bewertete Veranstaltungen:", len(veranstaltungen))
print("Highlights:", len(highlights))

print("GENRE-VERTEILUNG:", verteilung)

print("FEHLER:", fehler)

print()
print("V15.6 TEST ABGESCHLOSSEN")
