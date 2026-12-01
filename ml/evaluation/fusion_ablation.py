"""SIMULATED fusion comparison. Pairs are synthetic (see CAVEAT). Not a benchmark."""
import argparse
import json
from pathlib import Path

import numpy as np
from app.fusion.rules import fuse
from app.schemas.common import Label, Modality, ModalityResult
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score

from ml.common import SEED, classification_metrics, threshold_for_fpr
from ml.evaluation.scoring import email_scores, url_scores

CAVEAT = ("Pairs are synthetic: URLs and emails come from unrelated datasets and were paired "
          "by true label. This assumes the modalities are independent given the label and never "
          "disagree about the truth, which favours fusion. Results demonstrate the mechanism under "
          "ideal conditions and do not show real-world superiority. Screenshot and credential "
          "modules have no labelled data and were not evaluated.")


def take(y, p, n):
    """First n scores of each class, class 0 then class 1."""
    return np.concatenate([p[y == c][:n] for c in (0, 1)])


def logit(p):
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def rule_scores(pu, pe, thr_u, thr_e):
    """Run the real fusion rules on each pair and return risk_score / 100."""
    def result(modality, p, thr):
        label = Label.PHISHING if p >= thr else Label.LEGITIMATE
        return ModalityResult(modality=modality, available=True, label=label, score=float(p * 100))
    return np.array([
        fuse([result(Modality.URL, a, thr_u), result(Modality.EMAIL, b, thr_e)]).risk_score / 100
        for a, b in zip(pu, pe)])


def bootstrap_diff(y, s1, s2, reps=1000):
    rng = np.random.default_rng(SEED)
    diffs = []
    for _ in range(reps):
        i = rng.integers(0, len(y), len(y))
        if y[i].min() == y[i].max():
            continue
        diffs.append(average_precision_score(y[i], s1[i]) - average_precision_score(y[i], s2[i]))
    return float(np.mean(diffs)), [float(v) for v in np.percentile(diffs, [2.5, 97.5])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000, help="pairs per class")
    ap.add_argument("--max-fpr", type=float, default=0.01)
    a = ap.parse_args()

    yu, _pu_all, cu, thr_u = url_scores(n_per_class=a.n)
    ye, _pe_all, ce, thr_e = email_scores(n_per_class=a.n)
    n = int(min((yu == 0).sum(), (yu == 1).sum(), (ye == 0).sum(), (ye == 1).sum(), a.n))
    pu, pe = take(yu, cu, n), take(ye, ce, n)
    y = np.r_[np.zeros(n), np.ones(n)].astype(int)
    print(f"{len(y)} simulated pairs ({n} per class)")

    rng = np.random.default_rng(SEED)
    perm = rng.permutation(len(y))
    A, B = perm[: len(y) // 2], perm[len(y) // 2:]

    scores = {"url_only": pu, "email_only": pe,
              "rule_fusion": rule_scores(pu, pe, thr_u, thr_e)}
    Z = np.column_stack([logit(pu), logit(pe)])
    stack = LogisticRegression(max_iter=1000).fit(Z[A], y[A])
    scores["stacked_lr (experiment, not served)"] = stack.predict_proba(Z)[:, 1]

    results = {}
    print(f"\n{'method':38s} PR-AUC  precision recall  FPR     (half B, threshold set on half A)")
    for name, s in scores.items():
        thr = threshold_for_fpr(y[A], s[A], a.max_fpr)
        m = classification_metrics(y[B], s[B], thr)
        results[name] = m
        print(f"{name:38s} {m['pr_auc']:.4f}  {m['precision']:.4f}   {m['recall']:.4f}  "
              f"{m['false_positive_rate']:.4f}")

    best = max(("url_only", "email_only"),
               key=lambda k: average_precision_score(y[A], scores[k][A]))
    mean, ci = bootstrap_diff(y[B], scores["rule_fusion"][B], scores[best][B])
    print(f"\nBest single modality (chosen on half A): {best}")
    print(f"PR-AUC difference rule_fusion - {best}: {mean:+.4f}, 95% interval [{ci[0]:+.4f}, {ci[1]:+.4f}]")
    if ci[0] <= 0 <= ci[1]:
        print("The interval includes 0: no demonstrated difference.")
    print("\nCAVEAT:", CAVEAT)

    out = Path("ml/artifacts/fusion")
    out.mkdir(parents=True, exist_ok=True)
    (out / "ablation.json").write_text(json.dumps({
        "caveat": CAVEAT, "pairs_per_class": n, "seed": SEED, "max_fpr": a.max_fpr,
        "metrics_half_b": results, "best_single": best,
        "pr_auc_diff_vs_best_single": {"mean": mean, "ci95": ci},
        "stacked_lr_coef": [float(c) for c in stack.coef_[0]],
        "not_evaluated": ["screenshot", "credential"],
    }, indent=2))
    print("saved ml/artifacts/fusion/ablation.json")


if __name__ == "__main__":
    main()