from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import Path as ApiPath
from fastapi.responses import JSONResponse

from app.database.repository import (
    add_feedback,
    as_utc,
    delete_analysis,
    get_analysis,
    list_analyses,
    stats,
)
from app.database.session import DbSession
from app.schemas.common import AnalysisReport, RiskCategory
from app.schemas.history import (
    AnalysisList,
    AnalysisListItem,
    FeedbackIn,
    FeedbackOut,
    Stats,
)
from app.security.auth import require_api_key
from app.services.evaluation import load_evaluation

router = APIRouter(tags=["history"], dependencies=[Depends(require_api_key)])

AnalysisId = Annotated[str, ApiPath(pattern=r"^[a-f0-9]{32}$")]
NOT_FOUND = "Analysis not found"


@router.get("/analyses/stats", response_model=Stats)  # declared first so "stats" is not read as an id
def analyses_stats(db: DbSession):
    return stats(db)


@router.get("/analyses", response_model=AnalysisList)
def analyses(
    db: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
    risk_category: RiskCategory | None = None,
):
    rows, total = list_analyses(db, limit, offset, risk_category.value if risk_category else None)
    items = [AnalysisListItem(
        analysis_id=r.id, created_at=as_utc(r.created_at), risk_category=r.risk_category,
        risk_score=r.risk_score, confidence=r.confidence, inputs_provided=r.input_kinds,
        url_host=r.url_host) for r in rows]
    return AnalysisList(items=items, total=total, limit=limit, offset=offset)


@router.get("/analyses/{analysis_id}", response_model=AnalysisReport)
def analysis_detail(analysis_id: AnalysisId, db: DbSession):
    row = get_analysis(db, analysis_id)
    if row is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return AnalysisReport.model_validate(row.report)


@router.get("/analyses/{analysis_id}/report")
def analysis_report(analysis_id: AnalysisId, db: DbSession):
    row = get_analysis(db, analysis_id)
    if row is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    body = {
        "format": "phishguard-report-v1",
        "notice": "Findings only. Raw inputs are not stored and URL query strings are removed. "
                  "This is an indicator report, not a safety verdict.",
        "report": row.report,
    }
    return JSONResponse(
        content=body,
        headers={"Content-Disposition": f'attachment; filename="phishguard-{analysis_id}.json"'},
    )


@router.delete("/analyses/{analysis_id}")
def analysis_delete(analysis_id: AnalysisId, db: DbSession):
    if not delete_analysis(db, analysis_id):
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return {"deleted": True}


@router.post("/feedback", response_model=FeedbackOut)
def feedback(req: FeedbackIn, db: DbSession):
    row = add_feedback(db, req.analysis_id, req.rating, req.comment.strip() if req.comment else None)
    if row is None:
        raise HTTPException(status_code=404, detail=NOT_FOUND)
    return FeedbackOut(id=row.id, analysis_id=row.analysis_id, rating=row.rating,
                       created_at=as_utc(row.created_at))


@router.get("/evaluation")
def evaluation():
    return load_evaluation()