"""Deterministic DEMO scenarios for the fusion rules. Hand-built, not data, not a benchmark."""
from app.fusion.rules import fuse
from app.schemas.common import Label, Modality, ModalityResult

P, L, U = Label.PHISHING, Label.LEGITIMATE, Label.UNKNOWN


def r(m, label, score):
    return ModalityResult(modality=m, available=True, label=label, score=score)


def gone(m):
    return ModalityResult(modality=m, available=False)


URL, EM, SC, CR = Modality.URL, Modality.EMAIL, Modality.SCREENSHOT, Modality.CREDENTIAL
SCENARIOS = [
    ("all four agree on phishing", [r(URL, P, 92), r(EM, P, 85), r(SC, P, 80), r(CR, P, 90)], "high"),
    ("URL flagged, nothing else supplied", [r(URL, P, 90), gone(EM), gone(SC), gone(CR)], "high"),
    ("URL clear, email flagged (conflict)", [r(URL, L, 10), r(EM, P, 82), gone(SC), gone(CR)], "medium"),
    ("URL clear only", [r(URL, L, 5), gone(EM), gone(SC), gone(CR)], "low"),
    ("elevated screenshot rules, unknown label", [gone(URL), gone(EM), r(SC, U, 45), gone(CR)], "medium"),
    ("nothing usable", [gone(URL), gone(EM), gone(SC), gone(CR)], "insufficient_evidence"),
]
ok = 0
for name, results, expected in SCENARIOS:
    f = fuse(results)
    ok += f.risk_category.value == expected
    print(f"{name:42s} -> {f.risk_category.value:22s} score={f.risk_score} "
          f"conf={f.confidence:.2f} contradictions={len(f.contradictions)} (expected {expected})")
print(f"{ok}/{len(SCENARIOS)} as designed (these scenarios check the rules, not accuracy)")