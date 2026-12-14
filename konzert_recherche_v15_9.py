import re
from collections import Counter

from konzert_recherche_v15_8 import (
    REGELN,
    kandidaten,
    normalisieren
)

MAX_HIGHLIGHTS = REGELN["max_highlights"]
MIN_PUNKTE = REGELN["mindest_punktzahl"]

GENRE_LIMITS = {
    "Klassik": 5,
    "Jazz": 5,
    "Ballett": 2
}

KUENSTLER_BONUS = {
    "Gregory Porter": 25,
    "Glenn Miller": 15,
    "Xuefei Yang": 15,
    "Night of the Proms": 15,
    "MAXJOSEPH": 10,
    "The Tubs": 10,
    "Rudi Zapf": 10
}

WEIHNACHTS_ABZUG = [
    "Adventsmusik live vom Rathausbalkon",
    "Münchner Weihnachtssingen",
    "Singen unterm Christbaum",
    "Festkonzert bei Kerzenschein"
]

ZUSAETZLICHE_FILTER = [
    "Jazzworkshop",
    "Kinderkonzert",
    "Kinderballett"
]


def programm_schluessel(v):

    titel = v["titel"].casefold()

    titel = re.sub(
        r"\s*/\s*\d+\.\s*abo\b.*$",
        "",
        titel
    )

    return (
        normalisieren(titel),
        normalisieren(v["location"])
    )


print()
print("=" * 60)
print("MUENCHEN LIVE V15.9")
print("AUSGEWOGENE HIGHLIGHT-AUSWAHL")
print("=" * 60)

bewertet = []

for original in kandidaten:

    v = dict(original)
    v["gruende"] = list(original["gruende"])

    titel = v["titel"].casefold()

    if any(
        begriff.casefold() in titel
        for begriff in ZUSAETZLICHE_FILTER
    ):
        continue

    for kuenstler, bonus in KUENSTLER_BONUS.items():

        if kuenstler.casefold() in titel:

            v["punkte"] += bonus

            v["gruende"].append(
                f"Kuenstlerbonus (+{bonus})"
            )

            break

    for begriff in WEIHNACHTS_ABZUG:

        if begriff.casefold() in titel:

            v["punkte"] -= 20

            v["gruende"].append(
                "Allgemeine Weihnachtsveranstaltung (-20)"
            )

            break

    if "cuban christmas" in titel:

        v["genres"] = ["Weltmusik", "Klassik"]

    if "maxjoseph" in titel:

        v["genres"] = ["Weltmusik", "Jazz"]

    if v["punkte"] >= MIN_PUNKTE:

        bewertet.append(v)


bewertet.sort(
    key=lambda v: (
        -v["punkte"],
        v["datum"],
        v["uhrzeit"],
        v["titel"]
    )
)

bereinigt = []
bekannte_programme = set()

for v in bewertet:

    schluessel = programm_schluessel(v)

    if schluessel in bekannte_programme:
        continue

    bekannte_programme.add(schluessel)

    bereinigt.append(v)


highlights = []
genre_zaehler = Counter()

for v in bereinigt:

    genre = v["genres"][0]

    limit = GENRE_LIMITS.get(
        genre,
        MAX_HIGHLIGHTS
    )

    if genre_zaehler[genre] >= limit:
        continue

    highlights.append(v)

    genre_zaehler[genre] += 1

    if len(highlights) >= MAX_HIGHLIGHTS:
        break


highlights.sort(
    key=lambda v: (
        v["datum"],
        v["uhrzeit"],
        v["titel"]
    )
)

print()
print("=" * 60)
print("AUSGEWAEHLTE HIGHLIGHTS V15.9")
print("=" * 60)

for nummer, v in enumerate(highlights, start=1):

    print()

    print(
        nummer,
        "|", v["datum"],
        v["uhrzeit"],
        "|", v["titel"]
    )

    print("ORT:", v["location"])
    print("GENRE:", ", ".join(v["genres"]))
    print("PUNKTE:", v["punkte"])
    print("BEWERTUNG:", ", ".join(v["gruende"]))


print()
print("=" * 60)
print("GESAMTERGEBNIS V15.9")
print("=" * 60)

print("KANDIDATEN V15.8:", len(kandidaten))
print("NEU BEWERTET:", len(bewertet))
print("NACH PROGRAMMBEREINIGUNG:", len(bereinigt))
print("HIGHLIGHTS:", len(highlights))
print("GENRE-VERTEILUNG:", dict(genre_zaehler))

print()
print("V15.9 TEST ABGESCHLOSSEN")
