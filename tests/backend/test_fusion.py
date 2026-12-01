from app.fusion.rules import fuse, recommended_action
from app.schemas.common import Label, Modality, ModalityResult, RiskCategory


def mr(modality, label=Label.UNKNOWN, score=None, available=True):
    if not available:
        return ModalityResult(modality=modality, available=False)
    return ModalityResult(modality=modality, available=True, label=label, score=score)


def test_nothing_usable_is_insufficient_evidence():
    f = fuse([mr(Modality.URL, available=False), mr(Modality.EMAIL, available=False)])
    assert f.risk_category == RiskCategory.INSUFFICIENT_EVIDENCE
    assert f.risk_score is None and f.confidence == 0.0
    assert len(f.missing_modalities) == 4


def test_single_strong_flag_is_high_but_low_confidence():
    f = fuse([mr(Modality.URL, Label.PHISHING, 90)])
    assert f.risk_category == RiskCategory.HIGH
    assert f.confidence == 0.35


def test_single_weaker_flag_is_medium():
    assert fuse([mr(Modality.CREDENTIAL, Label.PHISHING, 60)]).risk_category == RiskCategory.MEDIUM


def test_two_flags_corroborate():
    f = fuse([mr(Modality.URL, Label.PHISHING, 80), mr(Modality.EMAIL, Label.PHISHING, 70)])
    assert f.risk_category == RiskCategory.HIGH
    assert f.risk_score == 90.0
    assert f.confidence == 0.55


def test_contradiction_is_reported_and_caps_at_medium():
    f = fuse([mr(Modality.URL, Label.LEGITIMATE, 10), mr(Modality.EMAIL, Label.PHISHING, 80)])
    assert f.contradictions
    assert f.risk_category == RiskCategory.MEDIUM
    assert abs(f.confidence - 0.40) < 1e-9


def test_missing_modalities_are_never_treated_as_safe():
    f = fuse([mr(Modality.URL, Label.LEGITIMATE, 5)])
    assert f.risk_category == RiskCategory.LOW
    assert f.confidence <= 0.35
    assert set(f.missing_modalities) == {Modality.EMAIL, Modality.SCREENSHOT, Modality.CREDENTIAL}
    assert any("does not prove" in r for r in f.uncertainty_reasons)


def test_unknown_label_with_elevated_score_is_medium():
    assert fuse([mr(Modality.SCREENSHOT, Label.UNKNOWN, 50)]).risk_category == RiskCategory.MEDIUM


def test_no_calibrated_probability_is_invented():
    assert fuse([mr(Modality.URL, Label.PHISHING, 90)]).calibrated_probability is None


def test_unavailable_modality_is_listed_missing():
    f = fuse([mr(Modality.URL, available=False), mr(Modality.EMAIL, Label.PHISHING, 80)])
    assert Modality.URL in f.missing_modalities


def test_low_wording_never_says_safe():
    f = fuse([mr(Modality.URL, Label.LEGITIMATE, 5)])
    assert "not proof of safety" in recommended_action(f)