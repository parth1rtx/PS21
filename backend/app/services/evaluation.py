import json
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
ART = _ROOT / "ml" / "artifacts"


def _read(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _model_rows(m: dict) -> list[dict]:
    rows = []
    for name, r in (m.get("models") or {}).items():
        try:
            t, c = r["test"], r["calibration"]
            rows.append({
                "name": name, "chosen": name == m.get("chosen"),
                "pr_auc": t["pr_auc"], "precision": t["precision"], "recall": t["recall"],
                "f1": t["f1"], "false_positive_rate": t.get("false_positive_rate"),
                "ece_raw": c["ece_raw"], "ece_calibrated": c["ece_calibrated"],
                "latency_ms": r["latency_ms_per_sample"],
            })
        except KeyError:
            continue
    return rows


def _module(kind: str, versions: list[str]) -> dict | None:
    for version in versions:
        m = _read(ART / kind / version / "metrics.json")
        if not isinstance(m, dict):
            continue
        keys = ("n", "pr_auc", "precision", "recall", "false_positive_rate",
                "fraction_correct", "only_class")
        return {
            "version": version, "split_sizes": m.get("split_sizes"),
            "models": _model_rows(m),
            "sanity_scrambled_label_pr_auc": m.get("sanity_scrambled_label_pr_auc"),
            "independent": [{"source": src, **{k: r.get(k) for k in keys}}
                            for src, r in (m.get("independent") or {}).items()],
        }
    return None


def _fusion() -> dict | None:
    a = _read(ART / "fusion" / "ablation.json")
    if not isinstance(a, dict):
        return None
    rows = [{"method": k, "pr_auc": v.get("pr_auc"), "precision": v.get("precision"),
             "recall": v.get("recall"), "false_positive_rate": v.get("false_positive_rate")}
            for k, v in (a.get("metrics_half_b") or {}).items()]
    d = a.get("pr_auc_diff_vs_best_single")
    return {
        "caveat": a.get("caveat"), "pairs_per_class": a.get("pairs_per_class"), "rows": rows,
        "best_single": a.get("best_single"),
        "pr_auc_diff": {"mean": d["mean"], "ci95": d["ci95"]} if d else None,
        "not_evaluated": a.get("not_evaluated", []),
    }


def load_evaluation() -> dict:
    return {
        "url": _module("url", ["url_v1"]),
        "email": _module("email", ["email_v1_clean", "email_v1"]),
        "fusion": _fusion(),
        "notes": [
            "Every value is read from result files saved by the evaluation scripts. Nothing is typed in by hand.",
            "A section that says 'not available' means that evaluation has not been run on this installation.",
            "Screenshot and credential modules are rule-based and have no labelled evaluation data.",
        ],
    }