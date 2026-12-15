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
    "Cuban Christmas": ["Weltmusik"],
    "Loisach Marci": ["Weltmusik"],
    "The Sweet Simones": ["Jazz"],
    "Alfons Hasenknopf": ["Weltmusik"],
    "Quadro Nuevo": ["Jazz", "Weltmusik"],
    "Ludwig Seuss": ["Blues"],
    "The Busters": ["Weltmusik"],
    "tAKiDA": ["Rock"],
    "LaFee": ["Pop", "Rock"],
    "Ensemble Barockin": ["Klassik"]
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
    "Meet & Greet",
    "Orden Ogan",
    "Blasting Bavaria Tour",
    "Punchfest",
    "Metal",
    "Death Metal",
    "Black Metal",
    "Power Metal",
    "Thrash Metal",
    "Industrial Metal"
]

AUSSCHLUESSE = (
    REGELN["ausschlussbegriffe"]
    + ZUSAETZLICHE_AUSSCHLUESSE
)

GENRE_BEGRIFFE = {
    "Ballett": [
        "ballett", "ballet"
    ],
    "Jazz": [
        "jazz", "swing", "bebop",
        "big band", "gypsy jazz",
        "smooth jazz", "jazzrock"
    ],
    "Klassik": [
        "klassik", "classical",
        "kammermusik", "oratorium",
        "barock", "barockmusik",
        "sinfoniekonzert",
        "meisterkonzert",
        "vivaldi", "beethoven",
        "mozart", "chopin",
        "oper", "operette"
    ],
    "Blues": [
        "blues", "boogie",
        "boogie-woogie", "bluesrock",
        "rhythm and blues"
    ],
    "Soul": [
        "soul", "neo soul",
        "motown"
    ],
    "Funk": [
        "funk", "funkrock"
    ],
    "Indie": [
        "indie", "indierock",
        "indie rock", "indie pop"
    ],
    "Alternative": [
        "alternative", "alternative rock"
    ],
    "Rock": [
        "rock", "rockmusik",
        "rock'n'roll", "rock and roll",
        "rockabilly", "soft rock",
        "folkrock"
    ],
    "Weltmusik": [
        "weltmusik", "world music",
        "folk", "folkmusik",
        "ska", "reggae", "latin",
        "afrobeat", "flamenco",
        "tango", "klezmer",
        "balkan", "crossover"
    ],
    "Singer-Songwriter": [
        "singer-songwriter",
        "singer songwriter",
        "songwriter", "liedermacher"
    ],
    "Pop": [
        "pop", "popmusik", "poprock"
    ]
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

    return bool(
        re.search(muster, text.casefold())
    )


def veranstaltungstext(v):

    return " ".join(
        str(v.get(feld) or "")
        for feld in [
            "titel",
            "beschreibung",
            "description"
        ]
    )


def ausschliessen(v):

    text = veranstaltungstext(v)

    if enthaelt(v["titel"], "PUR"):
        return "PUR vorerst ausgenommen"

    for begriff in AUSSCHLUESSE:

        if enthaelt(text, begriff):
            return begriff

    return None


def genre_erkennen(v):

    titel = v["titel"]
    text = veranstaltungstext(v)

    # Bekannte Kuenstler haben Vorrang
    for kuenstler, zuordnung in KUENSTLER_GENRES.items():

        if enthaelt(titel, kuenstler):

            if "Ballett" in zuordnung:
                return ["Ballett"]

            if "Klassik" in zuordnung:
                return []

            return sorted(
                [
                    g for g in zuordnung
                    if g in GENRE_PUNKTE
                ],
                key=lambda g: (-GENRE_PUNKTE[g], g)
            )

    genres = set()

    for genre, begriffe in GENRE_BEGRIFFE.items():

        for begriff in begriffe:

            if enthaelt(text, begriff):
                genres.add(genre)

    if "Ballett" in genres:
        return ["Ballett"]

    if "Klassik" in genres:
        return []

    # Nur bekannte Kalenderkategorien
    # als zusaetzlichen Hinweis verwenden
    kalender_genres = set(v.get("genres", []))

    if "Klassik" in kalender_genres:
        if not genres:
            return []

    for genre in ("Jazz", "Pop"):

        if genre in kalender_genres:
            genres.add(genre)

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
print("MUENCHEN LIVE V15.15")
print("VERBESSERTE GENRE-ERKENNUNG")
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
            "| Punkte:", punkte,
            "| Kalender:",
            ", ".join(sorted(v.get("genres", [])))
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
print("GESAMTERGEBNIS V15.15")
print("=" * 60)

print("RECHERCHIERTE VERANSTALTUNGEN:", len(veranstaltungen))
print("AUSGESCHLOSSEN:", ausgeschlossen)
print("ZU WENIG PUNKTE:", zu_wenig_punkte)
print("BEWERTETE KANDIDATEN:", len(kandidaten))
print("NACH BEREINIGUNG:", len(bereinigt))
print("HIGHLIGHTS:", len(highlights))
print("GENRE-VERTEILUNG:", genre_verteilung)

print()
print("V15.15 TEST ABGESCHLOSSEN")
