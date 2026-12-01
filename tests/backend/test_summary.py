from app.fusion.rules import fuse
from app.fusion.summary import build_summary
from app.schemas.common import Evidence, Label, Modality, ModalityResult


def result():
    return ModalityResult(
        modality=Modality.URL, available=True, label=Label.PHISHING, score=90,
        evidence=[Evidence(id="url.host_is_ip", severity="high",
                           description="Hostname is a raw IP address instead of a domain name")])


def test_summary_uses_only_existing_findings():
    r = result()
    s = build_summary([r], fuse([r]))
    assert "raw IP address" in s
    assert "Not analysed: email, screenshot, credential" in s


def test_summary_without_findings_adds_nothing_invented():
    r = ModalityResult(modality=Modality.URL, available=True, label=Label.LEGITIMATE, score=5)
    s = build_summary([r], fuse([r]))
    assert "Main observations" not in s
    assert "phishing" not in s.lower()