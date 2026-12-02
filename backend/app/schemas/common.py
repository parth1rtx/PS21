from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class Modality(str, Enum):
    URL = "url"
    EMAIL = "email"
    SCREENSHOT = "screenshot"
    CREDENTIAL = "credential"


class Label(str, Enum):
    PHISHING = "phishing"
    LEGITIMATE = "legitimate"
    UNKNOWN = "unknown"  # not enough evidence; NEVER treated as safe


class Evidence(BaseModel):
    id: str                          # e.g. "url.ip_as_host"
    description: str                 # what was actually observed
    severity: str = "info"           # info / low / medium / high
    observed_value: str | None = None
    kind: str = "observation"        # "observation" = a fact, "model_inference" = model output
    source: str | None = None        # where it came from, e.g. "url_features"
    observed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ModalityResult(BaseModel):
    modality: Modality
    available: bool
    label: Label = Label.UNKNOWN
    probability: float | None = Field(default=None, ge=0, le=1)
    probability_calibrated: bool = False
    score: float | None = Field(default=None, ge=0, le=100)
    confidence: float | None = Field(default=None, ge=0, le=1)
    latency_ms: float | None = None
    evidence: list[Evidence] = []
    limitations: list[str] = []
    model_version: str | None = None

    @model_validator(mode="after")
    def check_consistency(self):
        if not self.available and (
            self.label != Label.UNKNOWN
            or self.probability is not None
            or self.score is not None
        ):
            raise ValueError("An unavailable modality cannot carry a verdict")
        if self.probability is not None and not self.probability_calibrated:
            raise ValueError("probability requires probability_calibrated=True")
        return self

class RiskCategory(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"


class FusionResult(BaseModel):
    risk_category: RiskCategory
    risk_score: float | None = Field(default=None, ge=0, le=100)
    risk_score_definition: str
    calibrated_probability: float | None = Field(default=None, ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    uncertainty_reasons: list[str] = []
    contradictions: list[str] = []
    missing_modalities: list[Modality] = []
    drivers: list[str] = []
    fusion_method: str


class AnalysisReport(BaseModel):
    analysis_id: str
    request_id: str | None = None
    created_at: datetime
    inputs_provided: list[Modality] = []
    saved: bool = False
    modalities: list[ModalityResult]
    fusion: FusionResult
    summary: str = ""
    recommended_action: str
    model_versions: dict[str, str]