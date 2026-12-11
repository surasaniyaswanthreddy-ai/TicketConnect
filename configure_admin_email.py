from pathlib import Path
import re

path = Path("advanced.py")
source = path.read_text(encoding="utf-8-sig")

pattern = r"(?ms)^def mail\(to, subject, body\):.*?(?=^def digest\()"

replacement = (
    "from admin_email import send_admin_email as mail\n\n"
)

if "from admin_email import send_admin_email as mail" not in source:

    source, count = re.subn(
        pattern,
        replacement,
        source
    )

    if count != 1:
        raise SystemExit(
            "Existing mail function not recognized. Backend unchanged."
        )

    compile(source, str(path), "exec")

    path.write_text(source, encoding="utf-8")

print("Admin email service connected.")
