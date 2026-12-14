import urllib.request
from html.parser import HTMLParser

URL = "https://www.staatsoper.de/spielplan"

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

print("MUENCHEN LIVE V14")
print("QUELLENTEST BALLETT")
print("=" * 50)

try:
    anfrage = urllib.request.Request(
        URL,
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

    print("=" * 50)
    print("QUELLENTEST ABGESCHLOSSEN")

except Exception as fehler:
    print("FEHLER:", fehler)
    raise
