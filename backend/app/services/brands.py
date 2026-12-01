import difflib
import re
from urllib.parse import urlsplit

from app.services.url_features import registered_domain

# STARTING LIST ONLY. Verify each domain on the brand's official site before relying on it.
BRANDS: dict[str, dict[str, list[str]]] = {
    "PayPal": {"names": ["paypal"], "domains": ["paypal.com"]},
    "Microsoft": {"names": ["microsoft", "outlook", "office 365"],
                  "domains": ["microsoft.com", "live.com", "office.com",
                              "microsoftonline.com", "outlook.com"]},
    "Google": {"names": ["google", "gmail"], "domains": ["google.com", "gmail.com"]},
    "Apple": {"names": ["apple id", "icloud"], "domains": ["apple.com", "icloud.com"]},
    "Amazon": {"names": ["amazon"], "domains": ["amazon.com", "amazon.in"]},
    "Facebook": {"names": ["facebook"], "domains": ["facebook.com", "fb.com"]},
    "Instagram": {"names": ["instagram"], "domains": ["instagram.com"]},
    "Netflix": {"names": ["netflix"], "domains": ["netflix.com"]},
    "LinkedIn": {"names": ["linkedin"], "domains": ["linkedin.com"]},
    "Dropbox": {"names": ["dropbox"], "domains": ["dropbox.com"]},
    "DHL": {"names": ["dhl"], "domains": ["dhl.com"]},
}

LOGIN_TERMS = ["sign in", "log in", "login", "password", "username", "email address",
               "forgot password", "verify your", "confirm your", "account"]

_NONWORD = re.compile(r"[^a-z0-9]+")


def _norm(text: str) -> str:
    return " " + _NONWORD.sub(" ", text.lower()).strip() + " "


def detect_brands(text: str) -> dict[str, int]:
    """Brand name -> number of times it appears in the text. Most frequent first."""
    low = _norm(text)
    found: dict[str, int] = {}
    for brand, info in BRANDS.items():
        n = sum(low.count(_norm(name)) if " " in name.strip() else
                len(re.findall(rf"\b{re.escape(name)}\b", low)) for name in info["names"])
        if n:
            found[brand] = n
    return dict(sorted(found.items(), key=lambda kv: -kv[1]))


def find_login_terms(text: str) -> list[str]:
    low = _norm(text)
    return [t for t in LOGIN_TERMS if _norm(t) in low]


def hostname_of(url: str) -> str:
    return (urlsplit(url).hostname or "").lower()


def domain_belongs_to(brand: str, host: str) -> bool:
    return registered_domain(host) in BRANDS[brand]["domains"]


def url_brand_hints(host: str) -> list[tuple[str, str]]:
    """Brands that the hostname imitates without being the real domain.

    Returns (brand, kind) where kind is 'contains_name' or 'lookalike'.
    """
    hints: list[tuple[str, str]] = []
    labels = [x for x in _NONWORD.split(host) if x]
    for brand, info in BRANDS.items():
        if domain_belongs_to(brand, host):
            continue
        for name in info["names"]:
            if " " in name:
                continue
            if name in host:
                hints.append((brand, "contains_name"))
                break
            if any(len(lab) >= 4 and lab != name and
                   difflib.SequenceMatcher(None, lab, name).ratio() >= 0.8 for lab in labels):
                hints.append((brand, "lookalike"))
                break
    return hints