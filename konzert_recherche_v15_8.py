import json
import re
from pathlib import Path
from konzert_recherche_v15_7 import veranstaltungen

REGELDATEI = Path(__file__).with_name("highlight_regeln.json")

with REGELDATEI.open(encoding="utf-8") as datei:
    REGELN = json.load(datei)

MAX_HIGHLIGHTS = REGELN["max_highlights"]
MIN_PUNKTE = REGELN["mindest_punktzahl"]

GENRE_PUNKTE = REGELN["musikrichtungen"]

KUENSTLER_GENRES = {
    "Gregory Porter": ["Jazz", "Soul"],
    "Glenn Miller": ["Jazz"],
    "Chris Hopkins": ["Jazz"],
    "MAXJOSEPH": ["Weltmusik", "Jazz"],
    "The Tubs": ["Indie", "Alternative"],
    "Vlado Grizelj": ["Jazz"],
    "Xuefei Yang": ["Klassik"],
    "Danger Dan": ["Singer-Songwriter"],
    "Night of the Proms": ["Klassik", "Pop"],
    "Der Nussknacker": ["Ballett"],
    "Adventsmusik": ["Klassik"],
    "CelloNation": ["Klassik"],
    "Rudi Zapf": ["Weltmusik"],
    "Cuban Christmas": ["Weltmusik"]
}

ZUSAETZLICHE_AUSSCHLUESSE = [
    "Mental Cruelty",
    "Half Me",
    "Necrosabbat",
    "Dominum",
    "Indecent Behavior",
    "VIP Package",
    "Upgrade",
    "Ticketpaket",
    "Meet & Greet"
]

AUSSCHLUESSE = (
    REGELN["ausschlussbegriffe"]
    + ZUSAETZLICHE_AUSSCHLUESSE
)

GENRE_BEGRIFFE = {
    "Ballett": ["ballett", "ballet"],
    "Jazz": ["jazz", "swing"],
    "Klassik": [
        "klassik", "classical", "classics",
        "kammermusik", "oratorium"
    ],
    "Blues": ["blues"],
    "Soul": ["soul"],
    "Funk": ["funk"],
    "Indie": ["indie", "indierock"],
    "Alternative": ["alternative"],
    "Rock": ["rock", "indierock"],
    "Weltmusik": ["weltmusik", "world music"],
    "Singer-Songwriter": ["singer-songwriter"],
    "Pop": ["pop"]
}

PROGRAMM_BEGRIFFE = [
    "orchestra",
    "orchester",
    "symphonie",
    "sinfonie",
    "meisterkonzert"
]


def enthaelt(text, begriff):

    muster = (
        r"(?<!\w)"
        + re.escape(begriff.casefold())
        + r"(?!\w)"
    )

    return bool(re.search(muster, text.casefold()))


def ausschliessen(v):

    titel = v["titel"]

    if enthaelt(titel, "PUR"):
        return "PUR vorerst ausgenommen"

    for begriff in AUSSCHLUESSE:

        if enthaelt(titel, begriff):
            return begriff

    return None


def genre_erkennen(v):

    titel = v["titel"]

    genres = set(v["genres"])

    for genre, begriffe in GENRE_BEGRIFFE.items():

        for begriff in begriffe:

            if enthaelt(titel, begriff):
                genres.add(genre)

    for kuenstler, zuordnung in KUENSTLER_GENRES.items():

        if enthaelt(titel, kuenstler):
            genres.update(zuordnung)

    if "Ballett" in genres:
        return ["Ballett"]

    if "Klassik" in genres:

        andere_genres = genres.intersection({
            "Jazz",
            "Blues",
            "Soul",
            "Funk",
            "Indie",
            "Alternative",
            "Rock",
            "Weltmusik",
            "Singer-Songwriter"
        })

        if not andere_genres:
            return []

        genres = andere_genres

    genres = {
        g for g in genres
        if g in GENRE_PUNKTE
    }

    return sorted(
        genres,
        key=lambda g: (-GENRE_PUNKTE[g], g)
    )


def bewerten(v, genres):

    if not genres:
        return 0, []

    punkte = max(
        GENRE_PUNKTE[g] for g in genres
    )

    gruende = [
        f"Genre: {genres[0]} ({punkte})"
    ]

    for ort in REGELN["bevorzugte_veranstaltungsorte"]:

        if enthaelt(v["location"], ort):

            bonus = REGELN["veranstaltungsort_bonus"]

            punkte += bonus

            gruende.append(
                f"Veranstaltungsort (+{bonus})"
            )

            break

    for begriff in PROGRAMM_BEGRIFFE:

        if enthaelt(v["titel"], begriff):

            bonus = REGELN["highlight_bonus"][
                "besonderes_konzertprogramm"
            ]

            punkte += bonus

            gruende.append(
                f"Konzertprogramm (+{bonus})"
            )

            break

    return punkte, gruende


def normalisieren(text):

    text = text.casefold()
    text = re.sub(r"[^\w\s]", " ", text)

    return " ".join(text.split())


print()
print("=" * 60)
print("MUENCHEN LIVE V15.12")
print("HIGHLIGHT-AUSWAHL OHNE KLASSIK")
print("=" * 60)

kandidaten = []
ausgeschlossen = 0
zu_wenig_punkte = 0

for v in veranstaltungen.values():

    grund = ausschliessen(v)

    if grund:

        ausgeschlossen += 1

        print(
            "AUSGESCHLOSSEN:",
            v["titel"],
            "|", grund
        )

        continue

    genres = genre_erkennen(v)

    punkte, gruende = bewerten(v, genres)

    if punkte < MIN_PUNKTE:

        zu_wenig_punkte += 1

        print(
            "NICHT AUSGEWAEHLT:",
            v["titel"],
            "| Punkte:", punkte
        )

        continue

    eintrag = dict(v)

    eintrag["genres"] = genres
    eintrag["punkte"] = punkte
    eintrag["gruende"] = gruende

    kandidaten.append(eintrag)


kandidaten.sort(
    key=lambda v: (
        -v["punkte"],
        v["datum"],
        v["uhrzeit"],
        v["titel"]
    )
)

bereinigt = []
bekannt = set()

for v in kandidaten:

    schluessel = (
        normalisieren(v["titel"]),
        normalisieren(v["location"])
    )

    if REGELN["filter"]["wiederholungen_zusammenfassen"]:

        if schluessel in bekannt:
            continue

    bekannt.add(schluessel)
    bereinigt.append(v)


highlights = bereinigt[:MAX_HIGHLIGHTS]

highlights.sort(
    key=lambda v: (
        v["datum"],
        v["uhrzeit"],
        v["titel"]
    )
)

print()
print("=" * 60)
print("AUSGEWAEHLTE HIGHLIGHTS")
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


genre_verteilung = {}

for v in highlights:

    genre = v["genres"][0]

    genre_verteilung[genre] = (
        genre_verteilung.get(genre, 0) + 1
    )

print()
print("=" * 60)
print("GESAMTERGEBNIS V15.12")
print("=" * 60)

print("RECHERCHIERTE VERANSTALTUNGEN:", len(veranstaltungen))
print("AUSGESCHLOSSEN:", ausgeschlossen)
print("ZU WENIG PUNKTE:", zu_wenig_punkte)
print("BEWERTETE KANDIDATEN:", len(kandidaten))
print("NACH BEREINIGUNG:", len(bereinigt))
print("HIGHLIGHTS:", len(highlights))
print("GENRE-VERTEILUNG:", genre_verteilung)

print()
print("V15.12 TEST ABGESCHLOSSEN")
