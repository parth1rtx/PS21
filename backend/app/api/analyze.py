import logging

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.exc import SQLAlchemyError

from app.database.repository import save_report
from app.database.session import DbSession
from app.schemas.common import AnalysisReport, ModalityResult
from app.schemas.requests import EmailRequest, HtmlRequest, UrlRequest
from app.services.analysis_service import NoInputError, run_analysis
from app.services.credential_service import InvalidHtmlError, analyze_credentials
from app.services.email_service import analyze_email
from app.services.image_security import MAX_BYTES, ImageTooLargeError, InvalidImageError
from app.services.screenshot_service import analyze_screenshot
from app.services.url_features import InvalidUrlError
from app.services.url_service import analyze_url

log = logging.getLogger("phishguard")

router = APIRouter(prefix="/analyze", tags=["analyze"])
FIELD_LIMITS = {"url": 2048, "email_subject": 998, "email_body": 200_000, "html": 500_000}

@router.post("/credentials", response_model=ModalityResult)
def analyze_credentials_endpoint(req: HtmlRequest):
    try:
        return analyze_credentials(req.html, req.url.strip() if req.url else None)
    except (InvalidHtmlError, InvalidUrlError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post("/email", response_model=ModalityResult)
def analyze_email_endpoint(req: EmailRequest):
    return analyze_email(req.subject, req.body)

@router.post("/url", response_model=ModalityResult)
def analyze_url_endpoint(req: UrlRequest):
    try:
        return analyze_url(req.url)
    except InvalidUrlError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post("/screenshot", response_model=ModalityResult)
def analyze_screenshot_endpoint(file: UploadFile = File(...), url: str | None = Form(default=None)):
    data = file.file.read(MAX_BYTES + 1)  # never read more than the limit allows
    try:
        return analyze_screenshot(data, url if url and url.strip() else None)
    except ImageTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except (InvalidImageError, InvalidUrlError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

@router.post("/multimodal", response_model=AnalysisReport)
def analyze_multimodal_endpoint(
    request: Request,
    db: DbSession,
    url: str | None = Form(default=None),
    email_subject: str | None = Form(default=None),
    email_body: str | None = Form(default=None),
    html: str | None = Form(default=None),
    save: bool = Form(default=True),
    screenshot: UploadFile | None = File(default=None),
):
    fields = {"url": url, "email_subject": email_subject, "email_body": email_body, "html": html}
    for name, value in fields.items():
        if value and len(value) > FIELD_LIMITS[name]:
            raise HTTPException(status_code=422, detail=f"{name} is too long")
    image = screenshot.file.read(MAX_BYTES + 1) if screenshot and screenshot.filename else None
    try:
        report = run_analysis(url, email_subject, email_body, html, image,
                              request_id=getattr(request.state, "request_id", None))
    except ImageTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except (NoInputError, InvalidImageError, InvalidUrlError, InvalidHtmlError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if save:
        try:
            save_report(db, report, url)
            report.saved = True
        except SQLAlchemyError as exc:  # the analysis still works if the database is down
            db.rollback()
            log.error("Could not save analysis: %s", type(exc).__name__)
    return report