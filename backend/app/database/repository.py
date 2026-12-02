import re
from datetime import UTC, datetime
from urllib.parse import urlsplit

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.database.models import Analysis, Feedback
from app.schemas.common import AnalysisReport

_QUERY = re.compile(r"[?#]\S*")


def as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)  # SQLite drops the timezone


def _host(url: str | None) -> str | None:
    if not url or not url.strip():
        return None
    url = url.strip()
    try:
        host = urlsplit(url if "://" in url else "http://" + url).hostname
    except ValueError:
        return None
    return host[:255] if host else None


def sanitize(report: AnalysisReport) -> dict:
    """The JSON that gets stored: query strings and fragments are removed from evidence values."""
    data = report.model_dump(mode="json")
    data["saved"] = True
    for module in data["modalities"]:
        for item in module["evidence"]:
            if item.get("observed_value"):
                item["observed_value"] = _QUERY.sub("[query removed]", item["observed_value"])
    return data


def save_report(db: Session, report: AnalysisReport, url: str | None) -> None:
    db.add(Analysis(
        id=report.analysis_id, created_at=report.created_at, request_id=report.request_id,
        risk_category=report.fusion.risk_category.value, risk_score=report.fusion.risk_score,
        confidence=report.fusion.confidence,
        input_kinds=[m.value for m in report.inputs_provided],
        url_host=_host(url), report=sanitize(report),
    ))
    db.commit()


def get_analysis(db: Session, analysis_id: str) -> Analysis | None:
    return db.get(Analysis, analysis_id)


def list_analyses(db: Session, limit: int, offset: int, category: str | None):
    query = select(Analysis)
    count = select(func.count()).select_from(Analysis)
    if category:
        query = query.where(Analysis.risk_category == category)
        count = count.where(Analysis.risk_category == category)
    rows = db.scalars(
        query.order_by(Analysis.created_at.desc()).limit(limit).offset(offset)
    ).all()
    return rows, db.scalar(count) or 0


def stats(db: Session) -> dict:
    rows = db.execute(
        select(Analysis.risk_category, func.count()).group_by(Analysis.risk_category)
    ).all()
    by_category = {cat: n for cat, n in rows}
    return {"total": sum(by_category.values()), "by_category": by_category}


def delete_analysis(db: Session, analysis_id: str) -> bool:
    if db.get(Analysis, analysis_id) is None:
        return False
    db.execute(delete(Feedback).where(Feedback.analysis_id == analysis_id))  # SQLite ignores cascades
    db.execute(delete(Analysis).where(Analysis.id == analysis_id))
    db.commit()
    return True


def add_feedback(db: Session, analysis_id: str, rating: str, comment: str | None) -> Feedback | None:
    if db.get(Analysis, analysis_id) is None:
        return None
    row = Feedback(analysis_id=analysis_id, rating=rating, comment=(comment or None))
    db.add(row)
    db.commit()
    return row