import json

import numpy as np
import pandas as pd

from ml.common import SEED, group_split
from ml.evaluation.scoring import load_bundle
from ml.training.train_url import build_X

model, _, cfg = load_bundle("url", "url_v1")
if not hasattr(model, "booster_"):
    raise SystemExit("The chosen URL model is not LightGBM; nothing to explain this way.")
df = pd.read_csv("ml/data/processed/urls_clean.csv")
_, _, test = group_split(df, "domain")
sample = test.sample(min(3000, len(test)), random_state=SEED)
X = build_X(sample, cfg["feature_mode"] == "host_only")[cfg["feature_names"]]
contrib = model.predict(X, pred_contrib=True)[:, :-1]
importance = pd.Series(np.abs(contrib).mean(axis=0), index=X.columns).sort_values(ascending=False)
print(importance.round(4).to_string())
out = {"method": "mean absolute TreeSHAP contribution (log-odds, raw score)",
       "n": len(X), "importance": {k: float(v) for k, v in importance.items()}}
(json_path := __import__("pathlib").Path("ml/artifacts/url/url_v1/feature_importance.json")).write_text(
    json.dumps(out, indent=2))
print("saved", json_path)