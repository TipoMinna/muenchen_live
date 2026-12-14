import urllib.request
from html.parser import HTMLParser

URL = "https://www.feierwerk.de/konzert-kulturprogramm/kkp"

class TextParser(HTMLParser):
    def handle_data(self, data):
        text = " ".join(data.split())
        if text:
            print(text)

print("MUENCHEN LIVE V13")
print("QUELLENTEST FEIERWERK")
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
    print("QUELLENTEST ERFOLGREICH")

except Exception as fehler:
    print("FEHLER:", fehler)
