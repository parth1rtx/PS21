import json

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

FAKE = {
    "chosen": "lightgbm", "split_sizes": {"train": 10, "val": 2, "test": 2},
    "sanity_scrambled_label_pr_auc": 0.5,
    "models": {"lightgbm": {
        "test": {"pr_auc": 0.9, "precision": 0.9, "recall": 0.5, "f1": 0.6,
                 "false_positive_rate": 0.01},
        "calibration": {"ece_raw": 0.1, "ece_calibrated": 0.05},
        "latency_ms_per_sample": 1.0}},
}


def test_missing_results_are_reported_as_missing_not_invented(monkeypatch, tmp_path):
    monkeypatch.setattr("app.services.evaluation.ART", tmp_path)
    body = client.get("/api/v1/evaluation").json()
    assert body["url"] is None and body["email"] is None and body["fusion"] is None


def test_values_come_from_the_files(monkeypatch, tmp_path):
    folder = tmp_path / "url" / "url_v1"
    folder.mkdir(parents=True)
    (folder / "metrics.json").write_text(json.dumps(FAKE))
    monkeypatch.setattr("app.services.evaluation.ART", tmp_path)
    url = client.get("/api/v1/evaluation").json()["url"]
    assert url["version"] == "url_v1"
    assert url["models"][0]["pr_auc"] == 0.9 and url["models"][0]["chosen"] is True