import os
from pathlib import Path

import joblib

from app.schemas.common import (
    FusionResult,
    Label,
    Modality,
    ModalityResult,
    RiskCategory,
)

_ROOT = Path(__file__).resolve().parents[3]
_FUSION_DIR = Path(os.environ.get("PHISHGUARD_FUSION_MODEL_DIR", _ROOT / "ml/artifacts/fusion"))


def _load_stacked_lr():
    p = _FUSION_DIR / "stacked_lr.joblib"
    if not p.exists():
        return None
    try:
        return joblib.load(p)
    except (OSError, EOFError, ValueError):
        return None


_STACKED = _load_stacked_lr()

FUSION_VERSION = "stacked_lr_v1" if _STACKED is not None else "rule_based_v1"
ALL_MODALITIES = [Modality.URL, Modality.EMAIL, Modality.SCREENSHOT, Modality.CREDENTIAL]

CONFIDENCE_BY_SOURCES = {0: 0.0, 1: 0.35, 2: 0.55, 3: 0.75, 4: 0.90}
CORROBORATION_BONUS = 10
CONTRADICTION_PENALTY = 0.15
HIGH_SCORE = 75
ELEVATED_SCORE = 40

RISK_SCORE_DEFINITION = (
    "Hand-defined score from 0 to 100. It is not a probability. It is the highest score reported "
    "by any analysis module, plus 10 for each additional module that flagged phishing indicators "
    "(maximum 100). Module scores use different scales (model probabilities x 100 versus "
    "hand-written rule points), so it is a ranking aid, not a measurement. Missing modules never "
    "reduce the score and never count as safe; they lower the confidence instead."
)


def _names(results: list[ModalityResult]) -> str:
    return ", ".join(r.modality.value for r in results)


def fuse(results: list[ModalityResult]) -> FusionResult:
    usable = [r for r in results if r.available and r.score is not None]
    usable_kinds = {r.modality for r in usable}
    missing = [m for m in ALL_MODALITIES if m not in usable_kinds]

    flagged = [r for r in usable if r.label == Label.PHISHING]
    cleared = [r for r in usable if r.label == Label.LEGITIMATE]

    contradictions: list[str] = []
    if flagged and cleared:
        contradictions.append(
            f"{_names(flagged)} flagged phishing indicators, while {_names(cleared)} did not. "
            "The sources disagree."
        )

    # Risk score
    url_r = next((r for r in usable if r.modality == Modality.URL), None)
    email_r = next((r for r in usable if r.modality == Modality.EMAIL), None)
    calibrated_probability: float | None = None

    if (
        _STACKED is not None
        and url_r is not None
        and email_r is not None
        and url_r.probability is not None
        and email_r.probability is not None
        and url_r.probability_calibrated
        and email_r.probability_calibrated
    ):
        import math

        def _logit(p):
            p = min(max(p, 1e-4), 1 - 1e-4)
            return math.log(p / (1 - p))

        try:
            p = float(_STACKED.predict_proba([[_logit(url_r.probability), _logit(email_r.probability)]])[0][1])
            calibrated_probability = p
            risk_score = float(p * 100.0)
        except (ValueError, AttributeError, TypeError):
            calibrated_probability = None
            if usable:
                base = max(r.score for r in usable)
                bonus = CORROBORATION_BONUS * max(len(flagged) - 1, 0)
                risk_score = float(min(100, base + bonus))
            else:
                risk_score = None
    else:
        if usable:
            base = max(r.score for r in usable)
            bonus = CORROBORATION_BONUS * max(len(flagged) - 1, 0)
            risk_score = float(min(100, base + bonus))
        else:
            risk_score = None

    # Risk category
    if not usable:
        category = RiskCategory.INSUFFICIENT_EVIDENCE
    elif len(flagged) >= 2:
        category = RiskCategory.HIGH
    elif len(flagged) == 1:
        strong = risk_score >= HIGH_SCORE and not contradictions
        category = RiskCategory.HIGH if strong else RiskCategory.MEDIUM
    elif risk_score >= ELEVATED_SCORE:
        category = RiskCategory.MEDIUM
    else:
        category = RiskCategory.LOW

    # Confidence: how much evidence we had (not how risky it is)
    confidence = CONFIDENCE_BY_SOURCES[len(usable)]
    if usable:
        confidence = max(0.1, confidence - CONTRADICTION_PENALTY * len(contradictions))

    # Reasons for uncertainty
    reasons: list[str] = []
    if not usable:
        reasons.append("No analysis module produced a usable result.")
    if missing and usable:
        reasons.append("No usable result from: " + ", ".join(m.value for m in missing) + ".")
    if len(usable) == 1:
        reasons.append("Only one source of evidence was analysed.")
    if usable and not flagged:
        reasons.append("No module flagged phishing indicators. That does not prove the content is safe.")
    if contradictions:
        reasons.append("Sources disagree; see contradictions.")
    if usable:
        reasons.append("Module scores use different scales, so they are combined heuristically.")

    drivers = [f"{r.modality.value}: score {r.score:.0f}, label {r.label.value}"
               for r in sorted(usable, key=lambda r: -r.score)]

    return FusionResult(
        risk_category=category, risk_score=risk_score,
        risk_score_definition=RISK_SCORE_DEFINITION,
        calibrated_probability=calibrated_probability,
        confidence=confidence, uncertainty_reasons=reasons, contradictions=contradictions,
        missing_modalities=missing, drivers=drivers, fusion_method=FUSION_VERSION,
    )


def recommended_action(fusion: FusionResult) -> str:
    if fusion.risk_category == RiskCategory.INSUFFICIENT_EVIDENCE:
        return ("There was not enough usable evidence for an assessment. Provide a URL, email text, "
                "screenshot or page HTML, and do not treat this as a sign of safety.")
    if fusion.risk_category == RiskCategory.HIGH:
        return ("Do not click links, open attachments or enter credentials. Report the message "
                "to your security team or to the organisation being impersonated.")
    if fusion.risk_category == RiskCategory.MEDIUM:
        return ("Treat as suspicious. Verify through a separate trusted channel, such as typing "
                "the official address yourself or calling the organisation, before acting.")
    return ("No strong phishing indicators were found in the evidence analysed. This is not proof "
            "of safety. If the message asks for credentials or payment, verify it independently.")
