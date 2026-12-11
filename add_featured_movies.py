import json
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from datetime import datetime

file = Path("frontend/public/movies.json")

movies = json.loads(file.read_text(encoding="utf-8-sig")) if file.exists() else []

collections = {
    "Latest Releases": {
        "Telugu": [
            "Idupu Kayitham", "The Paradise"
        ],
        "Tamil": [
            "Jailer 2"
        ],
        "Hindi": [
            "Ramayana: Part 1", "Eetha", "Pyaade",
            "Maatrubhumi: May War Rest in Peace"
        ]
    },
    "2026 Hits": {
        "Telugu": [
            "Peddi", "Mana Shankara Vara Prasad Garu"
        ],
        "Tamil": [
            "Jana Nayagan", "Karuppu"
        ],
        "Hindi": [
            "Dhurandhar: The Revenge", "Border 2"
        ],
        "Kannada": ["Toxic"],
        "Malayalam": [
            "Bethlehem Kudumba Unit", "Aadu 3"
        ],
        "English": ["Spider-Man: Brand New Day"]
    },
    "Blockbuster Hits": {
        "Telugu": [
            "RRR", "Pushpa: The Rise",
            "Pushpa 2: The Rule",
            "Baahubali: The Beginning",
            "Baahubali 2: The Conclusion",
            "Kalki 2898 AD", "Salaar: Part 1",
            "Devara: Part 1", "Hanu-Man",
            "Magadheera", "Eega", "Rangasthalam",
            "Ala Vaikunthapurramuloo",
            "Srimanthudu", "Athadu", "Pokiri"
        ],
        "Tamil": [
            "Leo", "Vikram", "Jailer",
            "Master", "Kaithi", "Bigil",
            "Mersal", "Thuppakki", "Kaththi",
            "Amaran", "96", "Asuran",
            "Ponniyin Selvan: I",
            "Ponniyin Selvan: II",
            "Enthiran", "Sivaji: The Boss"
        ],
        "Hindi": [
            "Jawan", "Pathaan", "Animal",
            "Dangal", "3 Idiots", "PK",
            "Bajrangi Bhaijaan", "War",
            "Stree 2", "Gadar 2",
            "Chhaava", "Sultan",
            "Sanju", "Andhadhun", "Dhoom 3"
        ],
        "Kannada": [
            "KGF: Chapter 1", "KGF: Chapter 2",
            "Kantara", "777 Charlie",
            "Vikrant Rona", "Raajakumara",
            "Kirik Party"
        ],
        "Malayalam": [
            "Manjummel Boys", "Premalu",
            "Aavesham", "2018",
            "Drishyam", "Drishyam 2",
            "Lucifer", "Pulimurugan",
            "Bangalore Days", "Premam",
            "Minnal Murali", "Kumbalangi Nights"
        ],
        "English": [
            "Avatar", "Avatar: The Way of Water",
            "Avengers: Endgame",
            "Avengers: Infinity War",
            "Interstellar", "Inception",
            "Oppenheimer", "Titanic",
            "The Dark Knight", "Barbie",
            "Dune: Part Two", "Top Gun: Maverick",
            "Jurassic Park", "Gladiator"
        ],
        "Korean": [
            "Parasite", "Train to Busan",
            "The Host", "The Admiral: Roaring Currents"
        ],
        "Japanese": [
            "Your Name", "Spirited Away",
            "Suzume", "Godzilla Minus One"
        ]
    }
}

def get_movie(title):
    params = {
        "action": "query",
        "format": "json",
        "titles": title,
        "redirects": 1,
        "prop": "pageimages|info|pageprops",
        "piprop": "thumbnail",
        "pithumbsize": 500,
        "pilicense": "any",
        "inprop": "url"
    }

    url = "https://en.wikipedia.org/w/api.php?" + urlencode(params)

    req = Request(url, headers={
        "User-Agent": "TicketConnectPortfolio/1.0"
    })

    with urlopen(req, timeout=30) as r:
        data = json.load(r)

    page = next(iter(data.get("query", {}).get("pages", {}).values()), {})

    if "missing" in page or "disambiguation" in page.get("pageprops", {}):
        return {}

    if "film" not in page.get("pageprops", {}).get("wikibase-shortdesc", "").lower():
        return {}

    return page

backup = file.with_name("movies.backup.json")

if file.exists():
    backup.write_bytes(file.read_bytes())

for category, languages in collections.items():
    for language, titles in languages.items():
        for title in titles:

            existing = next((
                m for m in movies
                if m["title"].casefold() == title.casefold()
                and m["language"] == language
            ), None)

            if existing:
                existing["category"] = category
                print("Updated:", title)
                continue

            page = {}

            try:
                for candidate in [
                    title + " (2026 film)",
                    title + " (film)",
                    title
                ]:
                    page = get_movie(candidate)
                    if page:
                        break
                    time.sleep(0.3)

            except Exception as e:
                print("Photo lookup unavailable:", title)

            pageid = page.get("pageid")

            duplicate = next((
                m for m in movies
                if pageid and m.get("pageid") == pageid
            ), None)

            if duplicate:
                duplicate["category"] = category
                continue

            movies.append({
                "pageid": pageid or f"featured-{language}-{title}",
                "title": title,
                "language": language,
                "category": category,
                "poster": page.get("thumbnail", {}).get("source", ""),
                "source": page.get("fullurl", "")
            })

            print("Added:", title, flush=True)
            time.sleep(0.4)

priority = {
    "Latest Releases": 0,
    "2026 Hits": 1,
    "Blockbuster Hits": 2
}

movies.sort(key=lambda m: priority.get(m.get("category"), 3))

file.write_text(
    json.dumps(movies, ensure_ascii=False, indent=2),
    encoding="utf-8"
)

print("\nTOTAL MOVIES:", len(movies))
print("MOVIES WITH PHOTOS:", sum(bool(m.get("poster")) for m in movies))
print("FEATURED MOVIES:", sum(bool(m.get("category")) for m in movies))
print("MOVIE UPDATE COMPLETE")
