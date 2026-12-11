import json
import time
import getpass
import shutil
import datetime
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError

root = Path(__file__).resolve().parent
keyfile = root / ".tmdb_key"

key = keyfile.read_text().strip() if keyfile.exists() else ""
if not key:
    key = getpass.getpass("Enter TMDB v3 API key: ").strip()

languages = {
    "te": "Telugu",
    "ta": "Tamil",
    "hi": "Hindi",
    "ml": "Malayalam",
    "kn": "Kannada",
    "en": "English",
    "bn": "Bengali",
    "mr": "Marathi",
    "pa": "Punjabi",
    "gu": "Gujarati",
    "ko": "Korean",
    "ja": "Japanese",
    "fr": "French",
    "es": "Spanish",
    "zh": "Chinese",
    "ru": "Russian",
    "de": "German",
    "it": "Italian",
    "ar": "Arabic",
    "tr": "Turkish",
    "or": "Odia",
    "as": "Assamese",
    "ur": "Urdu",
    "th": "Thai",
    "pt": "Portuguese"
}

def request(path, **params):
    params["api_key"] = key
    url = "https://api.themoviedb.org/3/" + path
    for attempt in range(4):
        try:
            with urlopen(url + "?" + urlencode(params), timeout=30) as r:
                return json.load(r)
        except HTTPError as e:
            if e.code == 429:
                time.sleep(5 * (attempt + 1))
            else:
                raise RuntimeError(f"TMDB HTTP error {e.code}") from None
    raise RuntimeError("TMDB rate limit reached")

config = request("configuration")
keyfile.write_text(key, encoding="utf-8")

base = config["images"]["secure_base_url"]
sizes = config["images"]["poster_sizes"]
size = "w500" if "w500" in sizes else sizes[-1]

genres = {
    g["id"]: g["name"]
    for g in request("genre/movie/list")["genres"]
}

catalogue = root / "movie_catalogue.json"

records = json.loads(catalogue.read_text(encoding="utf-8")) if catalogue.exists() else []

known = {m["tmdb_id"] for m in records}

for code, language in languages.items():

    count = sum(m["language"] == language for m in records)

    print(f"\nImporting {language} movies...", flush=True)

    for page in range(1, 51):

        if count >= 200:
            break

        data = request(
            "discover/movie",
            with_original_language=code,
            sort_by="popularity.desc",
            include_adult="false",
            include_video="false",
            page=page,
            language="en-US"
        )

        for m in data.get("results", []):

            if count >= 200:
                break

            if m["id"] in known or not m.get("poster_path"):
                continue

            records.append({
                "tmdb_id": m["id"],
                "title": m["title"],
                "language": language,
                "genre": ", ".join(
                    genres.get(g, "") for g in m.get("genre_ids", [])
                ).strip(", "),
                "description": m.get("overview") or "Movie information unavailable.",
                "poster": base + size + m["poster_path"],
                "rating": m.get("vote_average", 0),
                "year": m.get("release_date", "")[:4]
            })

            known.add(m["id"])
            count += 1

        temp = catalogue.with_suffix(".tmp")
        temp.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
        temp.replace(catalogue)

        if page >= data.get("total_pages", 0):
            break

        time.sleep(0.25)

    print(f"{language}: {count}/200 movies", flush=True)

backup = Path.home() / "TicketConnectBackups" / datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
backup.mkdir(parents=True, exist_ok=True)

for name in ["main.py", "frontend/src.jsx", "frontend/style.css"]:
    shutil.copy2(root / name, backup / Path(name).name)

main = root / "main.py"
s = main.read_text(encoding="utf-8")

if "# MOVIE CATALOGUE UPGRADE" not in s:

    marker = "SEATS=["
    assert marker in s, "Unexpected backend structure"

    s = s.replace(marker, """# MOVIE CATALOGUE UPGRADE
import json
CATALOGUE_FILE = BASE / "movie_catalogue.json"
EXTRA_MOVIES = json.loads(CATALOGUE_FILE.read_text(encoding="utf-8")) if CATALOGUE_FILE.exists() and DB == str(BASE / "tickets.db") else []
DEMO_COUNT = len(MOVIES)
MOVIES.extend((m["title"], m["genre"], m["description"]) for m in EXTRA_MOVIES)
SEATS=[""", 1)

    start = s.index("def movies():")
    end = s.index("def valid(show):", start)

    s = s[:start] + """def movies():
 result = []
 for i,m in enumerate(MOVIES):
  extra = EXTRA_MOVIES[i-DEMO_COUNT] if i >= DEMO_COUNT else {"language":"English","rating":0,"year":"","poster":""}
  result.append({
   **extra,
   "id":i,
   "title":m[0],
   "genre":m[1],
   "description":m[2],
   "shows":[{"id":i*3+j,"time":t} for j,t in enumerate(["11:00 AM","3:00 PM","7:00 PM"])]
  })
 return result
""" + s[end:]

    compile(s, str(main), "exec")
    main.write_text(s, encoding="utf-8")

front = root / "frontend/src.jsx"
s = front.read_text(encoding="utf-8")

if "CATALOGUE_FILTERS" not in s:

    marker = "async function api(path,body)"

    assert marker in s, "Unexpected frontend structure"

    s = s.replace(marker, """// CATALOGUE_FILTERS
const [language,L]=useState('All'),[page,PG]=useState(1),[sort,ST]=useState('popular');
const filtered=movies.filter(m=>(language==='All'||m.language===language)&&m.title.toLowerCase().includes(search.toLowerCase()));
if(sort==='rating')filtered.sort((a,b)=>b.rating-a.rating);
if(sort==='latest')filtered.sort((a,b)=>String(b.year).localeCompare(String(a.year)));
const pages=Math.max(1,Math.ceil(filtered.length/24));
const current=Math.min(page,pages);
async function api(path,body)""", 1)

    old = "movies.filter(m=>m.title.toLowerCase().includes(search.toLowerCase())).map"

    assert old in s

    s = s.replace(old, "filtered.slice((current-1)*24,current*24).map", 1)

    s = s.replace(
        "<h2>Now showing</h2>",
        """<h2>Explore Movies</h2>
<div className="filters">
<select value={language} onChange={e=>{L(e.target.value);PG(1)}}>
<option value="All">All Languages</option>
{[...new Set(movies.map(m=>m.language).filter(Boolean))].sort().map(l=><option key={l}>{l}</option>)}
</select>
<select value={sort} onChange={e=>{ST(e.target.value);PG(1)}}>
<option value="popular">Default order</option>
<option value="rating">Highest rated</option>
<option value="latest">Latest releases</option>
</select>
<p>{filtered.length} movies available</p>
</div>""", 1)

    s = s.replace("onChange={e=>F(e.target.value)}", "onChange={e=>{F(e.target.value);PG(1)}}")

    s = s.replace(
        "<div className={'poster p'+m.id}>",
        """{m.poster?<img className="movie-photo" src={m.poster} alt={m.title} loading="lazy"/>:<div className={'poster p'+m.id}>""", 1)

    s = s.replace(
        "</span></div><h3>{m.title}</h3>",
        """</span></div>}<h3>{m.title}</h3><div className="movie-meta">{m.language} | {m.year} | Rating: {m.rating || 'N/A'}</div>""", 1)

    s = s.replace(
        "</article>)}</div>",
        """</article>)}</div>
<div className="pagination">
<button disabled={current<=1} onClick={()=>PG(current-1)}>Previous</button>
<span>Page {current} of {pages}</span>
<button disabled={current>=pages} onClick={()=>PG(current+1)}>Next</button>
</div>
<p className="credits"><a href="https://www.themoviedb.org" target="_blank" rel="noreferrer">Movie data and posters: TMDB</a>. This product uses the TMDB API but is not endorsed or certified by TMDB. All showtimes are simulated.</p>""", 1)

    front.write_text(s, encoding="utf-8")

css = root / "frontend/style.css"

if "/* ADVANCED CATALOGUE */" not in css.read_text(encoding="utf-8"):
    with css.open("a", encoding="utf-8") as f:
        f.write("""
/* ADVANCED CATALOGUE */
body{background:#0b0d17}
header{position:sticky;top:0;z-index:10}
.movies{grid-template-columns:repeat(auto-fill,minmax(210px,1fr))}
.movie-photo{width:100%;aspect-ratio:2/3;object-fit:cover;border-radius:12px;background:#242638}
article{overflow:hidden;transition:transform .2s}
article:hover{transform:translateY(-4px);border-color:#ff6b9d}
article p{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.filters,.pagination{display:flex;gap:12px;align-items:center;flex-wrap:wrap;padding:15px 0}
select{background:#1c1e2d;color:white;border:1px solid #55516a;border-radius:8px;padding:12px;font:inherit}
.movie-meta{color:#ffb66b;font-size:13px;margin-bottom:10px}
.pagination{justify-content:center}
.credits{color:#aaa;font-size:13px}
.credits a{color:#c5baff}
@media(max-width:600px){.movies{grid-template-columns:repeat(2,minmax(0,1fr))}article{padding:10px}}
""")

print("\n================================")
print("MOVIE IMPORT COMPLETE")
print("Total imported movies:", len(records))
print("Backup:", backup)
print("================================")
