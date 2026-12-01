"""Software sanity check on SYNTHETIC screenshots. Not a research benchmark."""
from pathlib import Path

from app.services.screenshot_service import analyze_screenshot

DIR = Path("ml/data/samples/screens")
CASES = [
    ("login_paypal.png", "http://paypa1-secure-login.xyz/signin", "mismatch"),
    ("login_paypal.png", "https://www.paypal.com/signin", "consistent"),
    ("login_microsoft.png", "http://microsoft.com.account-check.xyz", "mismatch"),
    ("login_generic.png", None, "none"),
    ("bakery.png", "http://example.com", "none"),
]

ok = 0
for name, url, expected in CASES:
    r = analyze_screenshot((DIR / name).read_bytes(), url)
    ids = {e.id for e in r.evidence}
    got = ("mismatch" if "screenshot.brand_domain_mismatch" in ids
           else "consistent" if "screenshot.brand_domain_consistent" in ids else "none")
    ok += got == expected
    print(f"{name:22s} {url!s:42s} expected={expected:10s} got={got:10s} "
          f"score={r.score} label={r.label.value}")
print(f"{ok}/{len(CASES)} as expected (tiny synthetic set: proves the code runs, not accuracy)")