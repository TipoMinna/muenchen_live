import urllib.request
import urllib.parse
from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

BASIS = "https://www.muenchen.de/veranstaltungen/event"

heute = datetime.now(ZoneInfo("Europe/Berlin")).date()
ende = heute + timedelta(days=6)


class LinkParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data):
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            titel = " ".join(
                " ".join(self.text).split()
            )

            url = urllib.parse.urljoin(
                BASIS, self.href
            )

            if titel:
                self.links.append((titel, url))

            self.href = None
            self.text = []


parameter = {
    "search": "true",
    "field_subevent_start_date_value_1[date]": str(heute),
    "field_subevent_end_date_value[date]": str(ende),
    "field_category_one_target_id[]": "27886",
    "title": "",
    "field_category_two_target_id": "",
    "field_subevent_tags_target_id": ""
}

url = BASIS + "?" + urllib.parse.urlencode(parameter)

print("MUENCHEN LIVE V15.3")
print("QUELLENTEST VERANSTALTUNGSDETAILS")
print("Zeitraum:", heute, "bis", ende)

anfrage = urllib.request.Request(
    url,
    headers={"User-Agent": "Mozilla/5.0"}
)

with urllib.request.urlopen(
    anfrage, timeout=30
) as antwort:

    print("HTTP STATUS:", antwort.status)

    html = antwort.read().decode(
        "utf-8", errors="ignore"
    )

parser = LinkParser()
parser.feed(html)

print()
print("GEFUNDENE LINKS")
print("=" * 50)

gesehen = set()

for titel, link in parser.links:

    if (titel, link) in gesehen:
        continue

    gesehen.add((titel, link))

    print(titel)
    print(link)
    print()

print("ANZAHL LINKS:", len(gesehen))
print("QUELLENTEST ABGESCHLOSSEN")
