import json
from pathlib import Path

import joblib
import pandas as pd

from ml.common import SEED, group_split
from ml.training.train_email import make_frame
from ml.training.train_url import build_X

ART = Path("ml/artifacts")


def load_bundle(kind: str, version: str):
    d = ART / kind / version
    if not (d / "model.joblib").exists():
        raise FileNotFoundError(f"No saved model in {d}")
    return (joblib.load(d / "model.joblib"), joblib.load(d / "calibrator.joblib"),
            json.loads((d / "config.json").read_text()))


def _balanced(df, n_per_class, seed):
    if n_per_class is None:
        return df
    parts = [df[df.label == c].sample(min(n_per_class, int((df.label == c).sum())),
                                      random_state=seed) for c in (0, 1)]
    return pd.concat(parts)


def url_scores(version="url_v1", n_per_class=None, seed=SEED):
    """Score the URL model's held-out test split. Returns (labels, raw, calibrated, threshold)."""
    model, cal, cfg = load_bundle("url", version)
    df = pd.read_csv("ml/data/processed/urls_clean.csv")
    _, _, test = group_split(df, "domain")
    test = _balanced(test, n_per_class, seed)
    X = build_X(test, cfg["feature_mode"] == "host_only")[cfg["feature_names"]]
    raw = model.predict_proba(X)[:, 1]
    return test["label"].values, raw, cal.predict(raw), cfg["threshold"]


def email_scores(version="email_v1_clean", source="CEAS_08", n_per_class=None, seed=SEED):
    """Score the email model on a source it never trained on."""
    if not (ART / "email" / version / "model.joblib").exists():
        version = "email_v1"
    model, cal, cfg = load_bundle("email", version)
    ind = pd.read_csv("ml/data/processed/emails_independent_test.csv")
    ind = _balanced(ind[ind["source"] == source], n_per_class, seed)
    raw = model.predict_proba(make_frame(ind))[:, 1]
    return ind["label"].values, raw, cal.predict(raw), cfg["threshold"]