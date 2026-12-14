import urllib.request
import urllib.parse
from html.parser import HTMLParser
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

heute = datetime.now(ZoneInfo("Europe/Berlin")).date()
ende = heute + timedelta(days=6)

BASIS = "https://www.muenchen.de/veranstaltungen/event"

class TextParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.ignorieren = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignorieren += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.ignorieren = max(0, self.ignorieren - 1)

    def handle_data(self, data):
        if not self.ignorieren:
            text = " ".join(data.split())
            if text:
                print(text)

print("MUENCHEN LIVE V15")
print("ZENTRALER QUELLENTEST")
print("Zeitraum:", heute, "bis", ende)

for suche in ["Jazz", "Ballett"]:

    print("=" * 50)
    print("SUCHE:", suche)

    parameter = {
        "search": "true",
        "field_subevent_start_date_value_1[date]": str(heute),
        "field_subevent_end_date_value[date]": str(ende),
        "title": "",
        "field_category_two_target_id": "",
        "field_subevent_tags_target_id": ""
    }

    if suche == "Jazz":
        parameter["field_category_one_target_id[]"] = "28104"
        parameter["field_category_two_target_id"] = "Jazz (28104)"
    else:
        parameter["title"] = "ballett"

    url = BASIS + "?" + urllib.parse.urlencode(parameter)

    try:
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

        parser = TextParser()
        parser.feed(html)

        print("SUCHE ABGESCHLOSSEN:", suche)

    except Exception as fehler:
        print("FEHLER:", fehler)

print("=" * 50)
print("QUELLENTEST V15 ABGESCHLOSSEN")
