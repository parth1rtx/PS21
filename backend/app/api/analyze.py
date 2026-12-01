from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.schemas.common import ModalityResult
from app.schemas.requests import EmailRequest, HtmlRequest, UrlRequest
from app.services.credential_service import InvalidHtmlError, analyze_credentials
from app.services.email_service import analyze_email
from app.services.image_security import MAX_BYTES, ImageTooLargeError, InvalidImageError
from app.services.screenshot_service import analyze_screenshot
from app.services.url_features import InvalidUrlError
from app.services.url_service import analyze_url

router = APIRouter(prefix="/analyze", tags=["analyze"])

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