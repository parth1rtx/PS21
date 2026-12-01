import ipaddress
import re
import time
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from app.schemas.common import Evidence, Label, Modality, ModalityResult
from app.services.brands import (
    detect_brands,
    domain_belongs_to,
    find_login_terms,
    hostname_of,
)
from app.services.url_features import normalize_url, registered_domain

MODEL_VERSION = "credential_rules_v1"
MAX_HTML_CHARS = 500_000


class InvalidHtmlError(ValueError):
    """Rejected HTML input. The message is safe to show to users."""


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def _site_of(host: str) -> str:
    """The 'owner' of a hostname: the IP itself, or the registered domain."""
    return host if _is_ip(host) else registered_domain(host)


def _safe_host(url: str) -> str | None:
    try:
        return (urlsplit(url).hostname or "").lower() or None
    except ValueError:
        return None


def _ev(id_, desc, sev, value=None):
    v = value if value is None or len(value) <= 80 else value[:77] + "..."
    return Evidence(id=id_, description=desc, severity=sev, observed_value=v,
                    kind="observation", source="html_static_analysis")

def inspect_forms(soup, page_url: str | None):
    """Return a list of dicts describing each form (never submits or fetches anything)."""
    page_host = _safe_host(page_url) if page_url else None
    page_site = _site_of(page_host) if page_host else None
    forms = []
    for form in soup.find_all("form"):
        passwords = form.find_all("input", attrs={"type": re.compile(r"^password$", re.IGNORECASE)})
        action = (form.get("action") or "").strip()
        info = {"has_password": bool(passwords), "action": action, "kind": "same_page",
                "dest_host": None, "cross_domain": False, "ip_dest": False,
                "insecure": False, "hidden_inputs": len(form.find_all(
                    "input", attrs={"type": re.compile(r"^hidden$", re.IGNORECASE)}))}
        scheme = urlsplit(action).scheme.lower() if action else ""
        if scheme in ("mailto", "javascript", "data"):
            info["kind"] = scheme
        elif action:
            target = urljoin(page_url, action) if page_url else action
            host = _safe_host(target)
            if host:
                info["dest_host"] = host
                info["kind"] = "other_host" if not page_site or _site_of(host) != page_site else "same_site"
                info["cross_domain"] = bool(page_site) and _site_of(host) != page_site
                info["ip_dest"] = _is_ip(host)
                info["insecure"] = urlsplit(target).scheme.lower() == "http"
            elif page_url:
                info["kind"] = "same_site"  # relative path resolved on the page's own site
        forms.append(info)
    return forms

def meta_refresh_target(soup, page_url: str | None) -> str | None:
    tag = soup.find("meta", attrs={"http-equiv": re.compile(r"^refresh$", re.IGNORECASE)})
    if not tag:
        return None
    m = re.search(r"url\s*=\s*['\"]?([^'\";]+)", tag.get("content", ""), re.IGNORECASE)
    if not m:
        return None
    target = urljoin(page_url, m.group(1).strip()) if page_url else m.group(1).strip()
    return _safe_host(target)

def analyze_credentials(html: str, url: str | None = None) -> ModalityResult:
    started = time.perf_counter()
    if not html or not html.strip():
        raise InvalidHtmlError("The HTML is empty")
    if len(html) > MAX_HTML_CHARS:
        raise InvalidHtmlError("The HTML is larger than 500,000 characters")
    page_url = normalize_url(url) if url else None  # raises InvalidUrlError
    page_host = hostname_of(page_url) if page_url else None

    soup = BeautifulSoup(html, "html.parser")  # reads text only: nothing runs, nothing loads
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    for tag in soup(["script", "style", "noscript"]):  # drop code so it is never read as page text
        tag.decompose()
    visible = soup.get_text(" ")[:20000]

    limitations = [
        "Rule-based baseline: not a trained detector, and it has no calibrated probability.",
        "Static analysis only: forms or scripts created by JavaScript after the page loads are not seen.",
        "Legitimate sites sometimes post to another domain (for example 'Sign in with ...'), so false alarms are possible.",
        "The brand list is small and hand-made. A missing finding does not mean the page is safe.",
    ]
    evidence: list[Evidence] = []
    score = 0

    forms = inspect_forms(soup, page_url)
    pw_forms = [f for f in forms if f["has_password"]]
    loose_pw = bool(soup.find("input", attrs={"type": re.compile(r"^password$", re.IGNORECASE)}))
    has_password = bool(pw_forms) or loose_pw

    if not has_password:
        evidence.append(_ev("credential.no_password_field",
                            "No password field was found in the provided HTML", "info"))
        return ModalityResult(
            modality=Modality.CREDENTIAL, available=True, label=Label.UNKNOWN, score=0.0,
            evidence=evidence, limitations=limitations, model_version=MODEL_VERSION,
            latency_ms=(time.perf_counter() - started) * 1000)

    score += 10
    n = max(len(pw_forms), 1)
    evidence.append(_ev("credential.password_field",
                        f"The page contains a password field ({n} form(s) with one)", "low"))

    if page_url is None:
        evidence.append(_ev("credential.no_url_to_compare",
                            "No page URL was provided, so form destinations and brands "
                            "could not be compared with the page's domain", "info"))

    for f in pw_forms:
        if f["kind"] == "mailto":
            score += 40
            evidence.append(_ev("credential.form_mailto",
                                "A password form sends its data to an email address", "high", f["action"]))
        elif f["kind"] == "javascript":
            evidence.append(_ev("credential.form_javascript_action",
                                "A password form is submitted by JavaScript, so its real destination is not visible",
                                "low"))
        if f["ip_dest"]:
            score += 25
            evidence.append(_ev("credential.form_ip_destination",
                                "A password form sends its data to a raw IP address", "high", f["dest_host"]))
        if f["cross_domain"]:
            score += 45
            evidence.append(_ev("credential.form_cross_domain",
                                "A password form sends its data to a different website than the page",
                                "high", f["dest_host"]))
        if f["insecure"]:
            evidence.append(_ev("credential.form_insecure_http",
                                "A password form sends its data over plain http", "medium",
                                f["dest_host"]))
        if f["dest_host"] and not f["cross_domain"] and page_url:
            evidence.append(_ev("credential.form_same_site",
                                "A password form sends its data to the page's own site", "info",
                                f["dest_host"]))
        if f["kind"] == "same_page" and page_url:
            evidence.append(_ev("credential.form_same_site",
                                "A password form has no external destination (posts to the page's own site)",
                                "info"))
        break  # describe the first password form; keeps evidence short

    login_terms = find_login_terms(title + " " + visible)
    if login_terms:
        evidence.append(_ev("credential.login_terms", "The page contains login-related wording",
                            "info", ", ".join(login_terms[:6])))

    brands = detect_brands(title + " " + visible)
    if brands:
        evidence.append(_ev("credential.brand_text", "Brand names found in the page text", "info",
                            ", ".join(f"{b} x{c}" for b, c in brands.items())))
        if page_host:
            top = next(iter(brands))
            if domain_belongs_to(top, page_host):
                evidence.append(_ev("credential.brand_domain_consistent",
                                    f"The page mentions {top} and its URL domain belongs to {top}",
                                    "info", page_host))
            else:
                score += 35
                evidence.append(_ev("credential.brand_domain_mismatch",
                                    f"The page mentions {top} and asks for a password, but its URL "
                                    f"domain is not a known {top} domain", "high", page_host))

    redirect_host = meta_refresh_target(BeautifulSoup(html, "html.parser"), page_url)
    if redirect_host and page_host and _site_of(redirect_host) != _site_of(page_host):
        score += 10
        evidence.append(_ev("credential.meta_refresh_cross_domain",
                            "The page automatically redirects to a different website", "medium",
                            redirect_host))

    score = min(score, 95)
    return ModalityResult(
        modality=Modality.CREDENTIAL, available=True,
        label=Label.PHISHING if score >= 60 else Label.UNKNOWN,
        score=float(score), evidence=evidence, limitations=limitations,
        model_version=MODEL_VERSION, latency_ms=(time.perf_counter() - started) * 1000)