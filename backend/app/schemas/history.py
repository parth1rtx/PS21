from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import RiskCategory


class AnalysisListItem(BaseModel):
    analysis_id: str
    created_at: datetime
    risk_category: RiskCategory
    risk_score: float | None
    confidence: float
    inputs_provided: list[str]
    url_host: str | None


class AnalysisList(BaseModel):
    items: list[AnalysisListItem]
    total: int
    limit: int
    offset: int


class Stats(BaseModel):
    total: int
    by_category: dict[str, int]


class FeedbackIn(BaseModel):
    analysis_id: str = Field(min_length=1, max_length=32)
    rating: Literal["correct", "incorrect", "unsure"]
    comment: str | None = Field(default=None, max_length=500)


class FeedbackOut(BaseModel):
    id: int
    analysis_id: str
    rating: str
    created_at: datetime