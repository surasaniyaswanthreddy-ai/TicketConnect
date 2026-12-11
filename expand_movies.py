from pathlib import Path

file = Path("add_movies.py")

if not file.exists():
    raise SystemExit("Previous add_movies.py file not found.")

source = file.read_text(encoding="utf-8-sig")

languages = [
    "Telugu", "Tamil", "Hindi", "Malayalam",
    "Kannada", "English", "Bengali", "Marathi",
    "Punjabi", "Gujarati", "Odia", "Assamese",
    "Urdu", "Bhojpuri", "Sanskrit", "Konkani",
    "Tulu", "Manipuri", "Nepali", "Sinhala",
    "Korean", "Japanese", "Chinese", "French",
    "Spanish", "German", "Italian", "Russian",
    "Arabic", "Turkish", "Thai", "Portuguese",
    "Persian", "Indonesian", "Malay", "Vietnamese",
    "Filipino", "Dutch", "Swedish", "Norwegian",
    "Danish", "Finnish", "Polish", "Greek",
    "Hebrew", "Hungarian", "Romanian", "Czech",
    "Ukrainian", "Burmese"
]

start = source.index("languages = [")
end = source.index("]", start) + 1

source = source[:start] + "languages = " + repr(languages) + source[end:]

compile(source, str(file), "exec")

file.write_text(source, encoding="utf-8")

print("Movie importer upgraded to 50 languages.")
