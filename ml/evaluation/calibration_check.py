import itertools

import numpy as np
from sklearn.metrics import brier_score_loss

from ml.common import ece
from ml.evaluation.scoring import email_scores, url_scores


def reliability(y, p, bins=10):
    rows = []
    for lo, hi in itertools.pairwise(np.linspace(0, 1, bins + 1)):
        m = (p >= lo) & ((p < hi) | (hi == 1.0))
        if m.any():
            rows.append((lo, hi, int(m.sum()), float(p[m].mean()), float(y[m].mean())))
    return rows


def report(name, y, raw, cal):
    print(f"\n=== {name} (n={len(y)}, phishing share {y.mean():.3f}) ===")
    print(f"ECE   raw {ece(y, raw):.4f} -> calibrated {ece(y, cal):.4f}")
    print(f"Brier raw {brier_score_loss(y, raw):.4f} -> calibrated {brier_score_loss(y, cal):.4f}")
    print("score range   n      mean predicted   actual phishing rate")
    for lo, hi, n, pm, ym in reliability(y, cal):
        print(f"{lo:.1f}-{hi:.1f}      {n:6d}   {pm:.3f}            {ym:.3f}")


y, raw, cal, _ = url_scores()
report("URL model on its in-source test split", y, raw, cal)
y, raw, cal, _ = email_scores()
report("Email model on INDEPENDENT source CEAS_08", y, raw, cal)