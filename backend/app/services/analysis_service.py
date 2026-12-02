import logging
import uuid
from datetime import UTC, datetime

from app.fusion.rules import FUSION_VERSION, fuse, recommended_action
from app.fusion.summary import build_summary
from app.schemas.common import AnalysisReport, Modality, ModalityResult
from app.services.credential_service import InvalidHtmlError, analyze_credentials
from app.services.email_service import analyze_email
from app.services.image_security import InvalidImageError
from app.services.screenshot_service import analyze_screenshot
from app.services.url_features import InvalidUrlError
from app.services.url_service import analyze_url

log = logging.getLogger("phishguard")


class NoInputError(ValueError):
    """The request contained no analysable input."""


def _missing(modality: Modality, reason: str) -> ModalityResult:
    return ModalityResult(modality=modality, available=False, limitations=[reason])


def _run(modality: Modality, fn) -> ModalityResult:
    """Run one module. Bad input is reported to the caller; unexpected failures are contained."""
    try:
        return fn()
    except (InvalidUrlError, InvalidImageError, InvalidHtmlError):
        raise
    except Exception as exc:  # noqa: BLE001
        # Log only the error type: messages could contain user content
        log.error("Module %s failed: %s", modality.value, type(exc).__name__)
        return _missing(modality, "This analysis step failed unexpectedly, so it was skipped.")


def run_analysis(url: str | None, subject: str | None, body: str | None,
                 html: str | None, image_bytes: bytes | None,
                 request_id: str | None = None) -> AnalysisReport:
    url = url.strip() if url and url.strip() else None
    has_email = bool((subject or "").strip() or (body or "").strip())
    has_html = bool(html and html.strip())
    has_image = image_bytes is not None
    if not (url or has_email or has_html or has_image):
        raise NoInputError("Provide at least one of: url, email text, screenshot, html")

    not_given = "This input was not provided."
    by_kind = {
        Modality.URL: _run(Modality.URL, lambda: analyze_url(url)) if url
        else _missing(Modality.URL, not_given),
        Modality.EMAIL: _run(Modality.EMAIL, lambda: analyze_email(subject or "", body or ""))
        if has_email else _missing(Modality.EMAIL, not_given),
        Modality.SCREENSHOT: _run(Modality.SCREENSHOT, lambda: analyze_screenshot(image_bytes, url))
        if has_image else _missing(Modality.SCREENSHOT, not_given),
        Modality.CREDENTIAL: _run(Modality.CREDENTIAL, lambda: analyze_credentials(html, url))
        if has_html else _missing(Modality.CREDENTIAL, not_given),
    }
    results = list(by_kind.values())
    fusion = fuse(results)
    versions = {r.modality.value: r.model_version for r in results if r.available and r.model_version}
    versions["fusion"] = FUSION_VERSION
    provided = [
        kind for kind, present in (
            (Modality.URL, bool(url)), (Modality.EMAIL, has_email),
            (Modality.SCREENSHOT, has_image), (Modality.CREDENTIAL, has_html),
        ) if present
    ]
    return AnalysisReport(
        summary=build_summary(results, fusion),
        analysis_id=uuid.uuid4().hex, request_id=request_id,
        created_at=datetime.now(UTC), modalities=results, fusion=fusion,
        recommended_action=recommended_action(fusion), model_versions=versions,
        inputs_provided=provided,
    )