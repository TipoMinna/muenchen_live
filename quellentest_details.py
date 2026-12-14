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

            text = " ".join(
                " ".join(
                    self.aktuell["text"]
                ).split()
            )

            url = urljoin(
                BASIS,
                self.aktuell["url"]
            )

            if text and url:
                self.links.append((text, url))

            self.aktuell = None


parameter = {
    "search": "true",
    "field_subevent_start_date_value_1[date]": str(heute),
    "field_subevent_end_date_value[date]": str(ende),
    "field_category_one_target_id[]": "27886",
    "title": "",
    "field_category_two_target_id": "",
    "field_subevent_tags_target_id": ""
}

url = SUCHE + "?" + urllib.parse.urlencode(parameter)

print("MUENCHEN LIVE V15.3")
print("QUELLENTEST VERANSTALTUNGSDETAILS V2")
print("Zeitraum:", heute, "bis", ende)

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

    print("HTTP STATUS:", antwort.status)

    html = antwort.read().decode(
        "utf-8",
        errors="ignore"
    )

parser = LinkParser()
parser.feed(html)

detail_links = []
gesehen = set()

for titel, link in parser.links:

    pfad = urlparse(link).path.rstrip("/")

    # Nur mögliche Veranstaltungsdetailseiten
    if "/veranstaltungen/" not in pfad:
        continue

    # Allgemeine Übersichtsseiten ausschließen
    if pfad in (
        "/veranstaltungen",
        "/veranstaltungen/event"
    ):
        continue

    schluessel = (titel.casefold(), link)

    if schluessel in gesehen:
        continue

    gesehen.add(schluessel)

    detail_links.append((titel, link))


print()
print("=" * 55)
print("GEFUNDENE VERANSTALTUNGS-DETAILKANDIDATEN")
print("=" * 55)

for titel, link in detail_links[:20]:

    print()
    print("TITEL:", titel)
    print("URL:", link)

print()
print("=" * 55)
print("ERGEBNIS")
print("=" * 55)

print("Alle Links:", len(parser.links))
print("Detailkandidaten:", len(detail_links))

if not detail_links:

    print()
    print("KEINE SEPARATEN DETAILLINKS GEFUNDEN")
    print("Die Trefferkarten muessen direkt untersucht werden.")

print()
print("QUELLENTEST V2 ABGESCHLOSSEN")
