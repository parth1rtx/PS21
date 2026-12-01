"""Software sanity check on SYNTHETIC HTML pages. Not a research benchmark."""
from pathlib import Path

from app.services.credential_service import analyze_credentials

DIR = Path("ml/data/samples/html")
CASES = [
    ("suspicious_login.html", "http://paypa1-secure.xyz/login", "phishing"),
    ("normal_login.html", "https://bakery-example.com/members", "unknown"),
    ("no_form.html", "http://example.com", "unknown"),
]
ok = 0
for name, url, expected in CASES:
    r = analyze_credentials((DIR / name).read_text(encoding="utf-8"), url)
    ok += r.label.value == expected
    print(f"{name:24s} score={r.score} label={r.label.value:9s} expected={expected}")
print(f"{ok}/{len(CASES)} as expected (3 hand-written pages: proves the code runs, not accuracy)")