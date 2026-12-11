import json
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode

languages = ['Telugu', 'Tamil', 'Hindi', 'Malayalam', 'Kannada', 'English', 'Bengali', 'Marathi', 'Punjabi', 'Gujarati', 'Odia', 'Assamese', 'Urdu', 'Bhojpuri', 'Sanskrit', 'Konkani', 'Tulu', 'Manipuri', 'Nepali', 'Sinhala', 'Korean', 'Japanese', 'Chinese', 'French', 'Spanish', 'German', 'Italian', 'Russian', 'Arabic', 'Turkish', 'Thai', 'Portuguese', 'Persian', 'Indonesian', 'Malay', 'Vietnamese', 'Filipino', 'Dutch', 'Swedish', 'Norwegian', 'Danish', 'Finnish', 'Polish', 'Greek', 'Hebrew', 'Hungarian', 'Romanian', 'Czech', 'Ukrainian', 'Burmese']

def query(**params):
    params.update(action="query", format="json")
    url = "https://en.wikipedia.org/w/api.php?" + urlencode(params)
    req = Request(url, headers={
        "User-Agent": "TicketConnectPortfolio/1.0 (educational movie catalogue)"
    })
    with urlopen(req, timeout=60) as response:
        return json.load(response)

output = Path("frontend/public/movies.json")
movies = json.loads(output.read_text(encoding="utf-8")) if output.exists() else []
known = {m["pageid"] for m in movies}

for language in languages:
    print(f"\nAdding {language} movies...", flush=True)

    count = sum(m["language"] == language for m in movies)
    continuation = {}

    while count < 200:
        try:
            data = query(
                generator="categorymembers",
                gcmtitle=f"Category:{language}-language films",
                gcmtype="page",
                gcmlimit=50,
                prop="pageimages|info",
                piprop="thumbnail",
                pithumbsize=500,
                pilicense="any",
                inprop="url",
                **continuation
            )

            for movie in data.get("query", {}).get("pages", {}).values():
                if count >= 200:
                    break

                if movie.get("ns") != 0:
                    continue

                if movie["pageid"] in known:
                    continue

                title = movie["title"]

                if title.startswith(("List of", "Category:")):
                    continue

                movies.append({
                    "pageid": movie["pageid"],
                    "title": title,
                    "language": language,
                    "poster": movie.get("thumbnail", {}).get("source", ""),
                    "source": movie.get("fullurl", "")
                })

                known.add(movie["pageid"])
                count += 1

            output.write_text(
                json.dumps(movies, ensure_ascii=False, indent=2),
                encoding="utf-8"
            )

            continuation = data.get("continue")

            if not continuation:
                break

            time.sleep(1)

        except Exception as error:
            print(f"{language}: {error}")
            break

    print(f"{language}: {count} movies", flush=True)

print("\nTOTAL MOVIES:", len(movies))
print("MOVIES WITH IMAGES:", sum(bool(m["poster"]) for m in movies))
print("CATALOGUE SAVED:", output)
