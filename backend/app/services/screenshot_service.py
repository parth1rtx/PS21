import time

from app.schemas.common import Evidence, Label, Modality, ModalityResult
from app.services.brands import (
    detect_brands,
    domain_belongs_to,
    find_login_terms,
    hostname_of,
    url_brand_hints,
)
from app.services.image_security import load_safe_image
from app.services.ocr import OcrUnavailableError, ocr_image
from app.services.url_features import normalize_url

MODEL_VERSION = "screenshot_rules_v1"


def _ev(id_, desc, sev, value=None, kind="observation", source="ocr_rules"):
    return Evidence(id=id_, description=desc, severity=sev, observed_value=value,
                    kind=kind, source=source)


def analyze_screenshot(data: bytes, url: str | None = None) -> ModalityResult:
    started = time.perf_counter()
    img = load_safe_image(data)  # raises InvalidImageError
    host = hostname_of(normalize_url(url)) if url else None  # raises InvalidUrlError

    try:
        text, n_words, mean_conf = ocr_image(img)
    except OcrUnavailableError:
        return ModalityResult(
            modality=Modality.SCREENSHOT, available=False,
            limitations=["OCR is not available on this server, so the screenshot was not analysed."])

    limitations = [
        "Rule-based baseline: not a trained detector, and it has no calibrated probability.",
        "Brand detection reads text only. Logos without text are not recognised.",
        "OCR can misread text, especially small, stylised or low-contrast text.",
        "Pages that offer 'Sign in with Google' and similar can mention a brand legitimately.",
        "The brand list is small and hand-made. Unlisted brands are not detected.",
        "A missing finding does not mean the page is safe.",
    ]
    evidence: list[Evidence] = []
    conf_txt = f"{mean_conf:.0f}/100" if mean_conf is not None else "n/a"
    evidence.append(_ev("screenshot.ocr_quality",
                        f"OCR read {n_words} words (mean OCR word confidence {conf_txt})",
                        "info", f"{n_words} words"))

    if n_words == 0:
        return ModalityResult(
            modality=Modality.SCREENSHOT, available=True, label=Label.UNKNOWN,
            evidence=evidence, model_version=MODEL_VERSION,
            limitations=["No readable text was found, so nothing could be assessed.", *limitations],
            latency_ms=(time.perf_counter() - started) * 1000)

    score = 0
    brands = detect_brands(text)
    login_terms = find_login_terms(text)

    if brands:
        evidence.append(_ev("screenshot.brand_text",
                            "Brand names found in the text of the page",
                            "info", ", ".join(f"{b} x{n}" for b, n in brands.items())))
    if len(login_terms) >= 2:
        score += 20
        evidence.append(_ev("screenshot.login_terms",
                            "The page contains login-related wording",
                            "low", ", ".join(login_terms[:6])))

    if host is None:
        evidence.append(_ev("screenshot.no_url_to_compare",
                            "No URL was provided, so brand and domain could not be compared",
                            "info"))
    else:
        if brands:
            top, count = next(iter(brands.items()))
            if domain_belongs_to(top, host):
                evidence.append(_ev("screenshot.brand_domain_consistent",
                                    f"The page mentions {top} and the URL domain belongs to {top}",
                                    "info", host))
            else:
                score += 55 if count >= 2 else 40
                evidence.append(_ev("screenshot.brand_domain_mismatch",
                                    f"The page mentions {top} but the URL domain is not a known {top} domain",
                                    "high", host))
        for brand, kind in url_brand_hints(host):
            score += 20
            how = "contains the name of" if kind == "contains_name" else "looks like a misspelling of"
            evidence.append(_ev("screenshot.brand_in_url_wrong_domain",
                                f"The URL {how} {brand} but is not a {brand} domain",
                                "medium", host))
            break  # count this hint once

    score = min(score, 95)
    label = Label.PHISHING if score >= 60 else Label.UNKNOWN
    return ModalityResult(
        modality=Modality.SCREENSHOT, available=True, label=label,
        score=float(score), evidence=evidence, limitations=limitations,
        model_version=MODEL_VERSION, latency_ms=(time.perf_counter() - started) * 1000)