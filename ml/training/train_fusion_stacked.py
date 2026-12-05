"""Train + persist the stacked-LR fusion meta-learner (production fusion model).

Fits LogisticRegression on logit(calibrated url prob), logit(calibrated email prob)
from the synthetic fusion pairs, exactly as the experiment script does. Saves the
meta-learner as ml/artifacts/fusion/stacked_lr.joblib plus a small config.
"""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression

from ml.common import SEED
from ml.evaluation.fusion_ablation import take, logit
from ml.evaluation.scoring import email_scores, url_scores


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    a = ap.parse_args()

    yu, _, cu, thr_u = url_scores(n_per_class=a.n)
    ye, _, ce, thr_e = email_scores(n_per_class=a.n)
    n = int(min((yu == 0).sum(), (yu == 1).sum(), (ye == 0).sum(), (ye == 1).sum(), a.n))
    pu, pe = take(yu, cu, n), take(ye, ce, n)
    y = np.r_[np.zeros(n), np.ones(n)].astype(int)

    rng = np.random.default_rng(SEED)
    perm = rng.permutation(len(y))
    A = perm[: len(y) // 2]
    Z = np.column_stack([logit(pu), logit(pe)])
    stack = LogisticRegression(max_iter=1000).fit(Z[A], y[A])

    out = Path("ml/artifacts/fusion")
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump(stack, out / "stacked_lr.joblib")
    (out / "stacked_lr_config.json").write_text(json.dumps({
        "version": "stacked_lr_v1",
        "coef": [float(c) for c in stack.coef_[0]],
        "intercept": float(stack.intercept_[0]),
        "training_split": "half A of synthetic fusion pairs, as in fusion_ablation.py",
        "threshold_half_a": 0.8767352291380874,
    }, indent=2))
    print("saved stacked_lr.joblib  coef=", stack.coef_[0], "intercept=", stack.intercept_[0])


if __name__ == "__main__":
    main()
