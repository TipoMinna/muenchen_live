import re
import json
import urllib.request
from pathlib import Path
from html.parser import HTMLParser
from datetime import datetime, timedelta, date
from zoneinfo import ZoneInfo

QUELLEN = {
    "Import Export": "https://import-export.cc/",
    "Muffatwerk": "https://www.muffatwerk.de/",
    "Unterfahrt": "https://www.unterfahrt.de/",
    "Feierwerk": "https://www.feierwerk.de/konzert-kulturprogramm/kkp"
}

DATEI = Path("konzerte.json")

jetzt = datetime.now(ZoneInfo("Europe/Berlin"))
heute = jetzt.date()
ende = heute + timedelta(days=30)

MONATE = [
    "JAN", "FEB", "MAR", "APR",
    "MAI", "JUN", "JUL", "AUG",
    "SEP", "OKT", "NOV", "DEZ"
]

veranstaltungen = []
fehler_quellen = []

print("MUENCHEN LIVE V14")
print(f"Quellenpruefung: {heute} bis {ende}")
print(f"Display: {heute} bis {heute + timedelta(days=6)}")


class TextParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.texte = []
        self.ignorieren = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.ignorieren += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.ignorieren = max(
                0, self.ignorieren - 1
            )

    def handle_data(self, data):
        if self.ignorieren:
            return

        text = " ".join(data.split())

        if text:
            self.texte.append(text)


def lade_webseite(url):

    anfrage = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(
        anfrage, timeout=30
    ) as antwort:
        html = antwort.read().decode(
            "utf-8", errors="ignore"
        )

    parser = TextParser()
    parser.feed(html)

    return parser.texte


def datum_erkennen(text):

    treffer = re.search(
        r"(\d{1,2})\.\s*(\d{1,2})\.(?:\s*(\d{4}))?",
        text
    )

    if not treffer:
        return None

    tag = int(treffer.group(1))
    monat = int(treffer.group(2))
    jahr = treffer.group(3)

    jahre = [int(jahr)] if jahr else [
        heute.year, heute.year + 1
    ]

    for j in jahre:

        try:
            datum = date(j, monat, tag)

            if heute <= datum <= ende:
                return datum

        except ValueError:
            continue

    return None


def titel_gueltig(titel):

    titel = titel.strip()

    if len(titel) < 3:
        return False

    if titel.startswith("+"):
        return False

    if re.match(
        r"^(support|special guest|special guests|"
        r"opening act|vorband)\b",
        titel,
        re.IGNORECASE
    ):
        return False

    if titel.casefold() in (
        "info", "tickets", "heute", "morgen",
        "event", "konzert", "kontakt", "newsletter",
        "get tickets", "see all", "rs:club",
        "rs:in_concert", "rs:podcasts"
    ):
        return False

    return True


def hinzufuegen(
    datum, titel, ort, uhrzeit="", kategorie="", beschreibung=""
):

    titel = titel.strip()

    if not datum or not titel_gueltig(titel):
        return

    if uhrzeit:
        try:
            uhrzeit = datetime.strptime(
                uhrzeit, "%H:%M"
            ).strftime("%H:%M")
        except ValueError:
            uhrzeit = ""

    eintrag = {
        "datum": datum.isoformat(),
        "uhrzeit": uhrzeit,
        "titel": titel,
        "ort": ort,
        "kategorie": kategorie,
        "beschreibung": beschreibung
    }

    for alt in veranstaltungen:

        if (
            alt["datum"] == eintrag["datum"]
            and alt["titel"].casefold() == titel.casefold()
            and alt["ort"] == ort
            and alt["uhrzeit"] == uhrzeit
        ):
            return

    veranstaltungen.append(eintrag)


def import_export(texte):

    for i, text in enumerate(texte):

        if not re.fullmatch(
            r"(?:Mo|Di|Mi|Do|Fr|Sa|So)\.?\s+"
            r"\d{1,2}\.\s*\d{1,2}\.",
            text
        ):
            continue

        datum = datum_erkennen(text)

        if not datum or i + 1 >= len(texte):
            continue

        titel = texte[i + 1]
        kategorie = texte[i - 1] if i > 0 else ""

        if kategorie not in (
            "Event", "Workshop", "Konzert", "Club"
        ):
            continue

        hinzufuegen(
            datum,
            titel,
            "Import Export",
            "",
            kategorie
        )


def muffatwerk(texte):

    kategorien = (
        "Konzert", "Party", "Poetry Slam",
        "Theater", "Lesung", "Kabarett"
    )

    for i, text in enumerate(texte):

        if not text.startswith("Ort:"):
            continue

        datum = datum_erkennen(text)

        if not datum or i == 0:
            continue

        titel = texte[i - 1]

        if not titel_gueltig(titel):
            continue

        ort = re.split(
            r"[–—-]\s*(?:Mo|Di|Mi|Do|Fr|Sa|So)",
            text.replace("Ort:", "", 1)
        )[0].strip()

        uhrzeit = ""

        if i + 1 < len(texte):

            zeit = re.search(
                r"\b\d{1,2}:\d{2}\b",
                texte[i + 1]
            )

            if zeit:
                uhrzeit = zeit.group()

        kategorie = ""

        for vorher in texte[max(0, i - 4):i]:

            if vorher in kategorien:
                kategorie = vorher

        hinzufuegen(
            datum,
            titel,
            ort,
            uhrzeit,
            kategorie
        )


def rote_sonne(texte):

    for i, text in enumerate(texte):

        if not re.fullmatch(
            r"\d{1,2}\.\d{1,2}\.\d{4}",
            text
        ):
            continue

        datum = datum_erkennen(text)

        if not datum:
            continue

        titel = ""

        for kandidat in texte[i + 1:i + 5]:

            if kandidat in ("|", ".", "-", ""):
                continue

            if re.fullmatch(
                r"\d{1,2}\.\d{1,2}\.\d{4}",
                kandidat
            ):
                break

            if kandidat.casefold() in (
                "get tickets", "see all",
                "rs:club", "rs:in_concert",
                "rs:podcasts"
            ):
                break

            if titel_gueltig(kandidat):
                titel = kandidat
                break

        if not titel:
            continue

        hinzufuegen(
            datum,
            titel,
            "Rote Sonne",
            "",
            "Club / Electronic"
        )


def unterfahrt(texte):
    muster = re.compile(
        r"(?:MO|DI|MI|DO|FR|SA|SO)[\s•·.]+"
        r"(\d{1,2}[.•·]\d{1,2}[.•·]\d{4})\s*,\s*"
        r"(\d{1,2})[\s•·:]+(\d{2})", re.IGNORECASE
    )
    for i, text in enumerate(texte):
        treffer = muster.fullmatch(text.strip())
        if not treffer or i == 0:
            continue
        titel = texte[i - 1]
        if re.search(r"abgesagt|cancelled|canceled|entfaellt|entfällt", titel, re.I):
            continue
        datum = datum_erkennen(treffer.group(1).replace("•", ".").replace("·", "."))
        zeit = f"{int(treffer.group(2)):02d}:{treffer.group(3)}"
        beschreibung = texte[i + 1] if i + 1 < len(texte) else ""
        if len(beschreibung) < 40 or muster.search(beschreibung):
            beschreibung = ""
        hinzufuegen(datum, titel, "Unterfahrt", zeit, "Jazz", beschreibung)


def feierwerk(texte):
    for i, text in enumerate(texte):
        if not re.fullmatch(r"(?:Mo|Di|Mi|Do|Fr|Sa|So)\.\s*\|", text, re.I):
            continue
        if i + 4 >= len(texte):
            continue
        datum = datum_erkennen(texte[i + 1])
        if not datum:
            continue
        j = i + 2
        ort = texte[j].lstrip("| ").strip()
        if not texte[j].startswith("|") or not ort:
            continue
        j += 1
        while j < len(texte) and texte[j].lstrip("| ").strip() == ort:
            j += 1
        if j + 1 >= len(texte):
            continue
        titel = texte[j]
        genre = texte[j + 1]
        if not genre.startswith("|") or not genre.lstrip("| "):
            continue
        if re.search(r"abgesagt|cancelled|entfällt", titel, re.I):
            continue
        weitere = []
        k = j + 2
        while k + 1 < len(texte) and not texte[k].startswith("|") and texte[k + 1].startswith("|"):
            if re.fullmatch(r"(?:Mo|Di|Mi|Do|Fr|Sa|So)\.\s*\|?", texte[k], re.I):
                break
            if not titel_gueltig(texte[k]):
                break
            weitere.append(texte[k])
            k += 2
        hinzufuegen(datum, titel, "Feierwerk / " + ort, "", genre.lstrip("| "), ", ".join(weitere))


def display_text(text):

    ersetzungen = {
        "ä": "ae",
        "ö": "oe",
        "ü": "ue",
        "Ä": "Ae",
        "Ö": "Oe",
        "Ü": "Ue",
        "ß": "ss",
        "–": "-",
        "—": "-"
    }

    for alt, neu in ersetzungen.items():
        text = text.replace(alt, neu)

    return text


def display_format(event):

    datum = date.fromisoformat(event["datum"])

    datum_text = (
        f"{datum.day:02d} "
        f"{MONATE[datum.month - 1]}"
    )

    if event["uhrzeit"]:
        datum_text += " | " + event["uhrzeit"]
    else:
        datum_text += " | Zeit offen"

    info1 = "Aktuelle Veranstaltung"
    info2 = "Details beim Veranstalter"

    if event["ort"] == "Rote Sonne":
        info1 = "Elektronische Clubkultur"
        info2 = "Programm: Rote Sonne"

    if event["ort"].startswith("Feierwerk / "):
        weitere = display_text(event.get("beschreibung", ""))
        info1 = ("Weitere Band: " + weitere)[:30] if weitere else "Live im Feierwerk"
        info2 = "Live im Feierwerk" if weitere else "Details beim Veranstalter"

    if event["ort"] == "Unterfahrt":
        info1 = "Live Jazz in der Unterfahrt"
        info2 = "Details beim Veranstalter"
        beschreibung = display_text(event.get("beschreibung", ""))
        if beschreibung:
            import textwrap
            zeilen = textwrap.wrap(beschreibung, width=30, break_long_words=False)
            if zeilen:
                info1 = zeilen[0]
                info2 = zeilen[1] if len(zeilen) > 1 else ""
                if len(zeilen) > 2:
                    info2 = info2[:27].rstrip() + "..."

    return {
        "datum": datum_text,
        "kuenstler": display_text(event["titel"]),
        "location": display_text(event["ort"]),
        "genre": display_text(
            event["kategorie"] or "LIVE EVENT"
        ).upper(),
        "info1": info1,
        "info2": info2,
        "preis": "Unbekannt"
    }


for ort, url in QUELLEN.items():

    print()
    print("RECHERCHE:", ort)

    try:

        texte = lade_webseite(url)
        vorher = len(veranstaltungen)

        if ort == "Import Export":
            import_export(texte)

        elif ort == "Muffatwerk":
            muffatwerk(texte)

        elif ort == "Rote Sonne":
            rote_sonne(texte)

        elif ort == "Unterfahrt":
            unterfahrt(texte)

        elif ort == "Feierwerk":
            feierwerk(texte)

        anzahl = len(veranstaltungen) - vorher

        print("Neue Veranstaltungen:", anzahl)

        if anzahl == 0:
            fehler_quellen.append(ort)

    except Exception as fehler:

        print("FEHLER:", fehler)
        fehler_quellen.append(ort)


# Persoenliche Auswahl: heute und die folgenden sechs Tage.
AUSGESCHLOSSEN = re.compile(
    r"\b(?:hip[\s-]*hop|rap|rapper|metal\w*|metalcore|techno|"
    r"electronic\w*|elektronisch\w*|experimental\w*|experimentell\w*|"
    r"avant[\s-]*garde|club|party|partys|parties|workshop\w*|"
    r"ausstellung\w*|theater|poetry\s+slam|lesung\w*|kabarett|oper|opera)\b", re.I
)
BEVORZUGT = re.compile(
    r"\b(?:jazz|blues|soul|funk|indie|alternative|rock|weltmusik|"
    r"world\s+music|klassik|classical|singer[\s-]*songwriter|ballett|ballet)\b", re.I
)
BESONDERS = re.compile(
    r"\b(?:premiere|gastspiel|jubilaeum|jubiläum|international\w*|"
    r"preisgekrönt\w*|award[\s-]*winning|special\s+concert)\b", re.I
)

def highlight_punkte(event):
    genre = event["kategorie"]
    text = " ".join((genre, event["titel"], event["beschreibung"]))
    if AUSGESCHLOSSEN.search(text):
        return None
    if not (BEVORZUGT.search(text) or genre.casefold() == "konzert"):
        return None
    return (3 if BEVORZUGT.search(genre) else 0) + (2 if BESONDERS.search(text) else 0) + (1 if event["beschreibung"] else 0)

kandidaten = []
for event in veranstaltungen:
    if not heute <= date.fromisoformat(event["datum"]) < heute + timedelta(days=7):
        continue
    punkte = highlight_punkte(event)
    if punkte is not None:
        kandidaten.append((punkte, event))

kandidaten.sort(key=lambda x: (-x[0], x[1]["datum"], x[1]["uhrzeit"] or "99:99", x[1]["titel"]))
veranstaltungen = [event for _, event in kandidaten[:10]]
print("HIGHLIGHTS FUER 7 TAGE:", len(veranstaltungen))

veranstaltungen.sort(
    key=lambda x: (
        x["datum"],
        x["uhrzeit"] or "99:99",
        x["titel"]
    )
)

print()
print("=" * 50)
print("GEFUNDENE VERANSTALTUNGEN")
print("=" * 50)

for event in veranstaltungen:

    print(
        event["datum"],
        "|",
        event["uhrzeit"] or "Uhrzeit unbekannt",
        "|",
        event["titel"],
        "|",
        event["ort"],
        "|",
        event["kategorie"]
    )


display_daten = {
    "projekt": "MUENCHEN LIVE",
    "demo": False,
    "aktualisiert": jetzt.isoformat(
        timespec="seconds"
    ),
    "konzerte": [
        display_format(event)
        for event in veranstaltungen
    ]
}

print()
print("DISPLAY JSON VORSCHAU")

print(json.dumps(
    display_daten,
    ensure_ascii=False,
    indent=2
))

print()

if fehler_quellen:

    print("WARNUNG: Quellen unvollstaendig.")
    print("Betroffene Quellen:", fehler_quellen)
    print("Bestehende Konzertdatei bleibt erhalten.")

else:

    temp_datei = DATEI.with_suffix(".tmp")

    temp_datei.write_text(
        json.dumps(
            display_daten,
            ensure_ascii=False,
            indent=2
        ) + "\n",
        encoding="utf-8"
    )

    temp_datei.replace(DATEI)

    print("KONZERTDATEI ERFOLGREICH AKTUALISIERT")
    print("Gespeicherte Veranstaltungen:",
          len(veranstaltungen))
    print("DISPLAY-FORMAT V14")

print()
print("MUENCHEN LIVE V14 ABGESCHLOSSEN")
