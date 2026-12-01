from app.schemas.common import FusionResult, ModalityResult

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def build_summary(modalities: list[ModalityResult], fusion: FusionResult) -> str:
    """Restate existing findings. Adds no new claims."""
    head = f"Overall assessment: {fusion.risk_category.value.replace('_', ' ')}"
    if fusion.risk_score is not None:
        head += f" (risk score {fusion.risk_score:.0f} of 100, confidence {fusion.confidence:.2f})"
    parts = [head + "."]

    findings = []
    for m in modalities:
        if not m.available:
            continue
        for e in m.evidence:
            if e.kind == "observation" and e.severity in SEVERITY_ORDER:
                findings.append((SEVERITY_ORDER[e.severity], m.modality.value, e.description))
    findings.sort(key=lambda f: f[0])
    if findings:
        parts.append("Main observations: " +
                     "; ".join(f"{mod}: {desc.rstrip('.')}" for _, mod, desc in findings[:3]) + ".")
    parts.extend(fusion.contradictions)
    if fusion.missing_modalities:
        parts.append("Not analysed: " + ", ".join(m.value for m in fusion.missing_modalities) + ".")
    return " ".join(parts)