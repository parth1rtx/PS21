"""Train DistilBERT on email text. Same split, same calibration and threshold rules
as train_email.py so the numbers are comparable. Saves its own artifact version.

DistilBERT needs a GPU or a lot of patience; on CPU this takes hours. The model is
trained once locally; inference (the part that ships in the API) runs on CPU.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import average_precision_score
from torch.utils.data import DataLoader, Dataset
from transformers import (
    DistilBertForSequenceClassification,
    DistilBertTokenizerFast,
    get_linear_schedule_with_warmup,
)

from ml.common import SEED, classification_metrics, ece, env_info
from ml.training.train_email import make_split  # same split as the LightGBM/TF-IDF model

MODEL_NAME = "distilbert-base-uncased"
ART = Path("ml/artifacts/email")


class EmailDataset(Dataset):
    def __init__(self, texts, labels, tokenizer, max_length):
        self.enc = tokenizer(texts, truncation=True, max_length=max_length, padding=False)
        self.labels = labels

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        item = {k: v[i] for k, v in self.enc.items()}
        item["labels"] = int(self.labels[i])
        return item


def collate(batch, pad_token_id):
    """Pad a batch to its own max length (dynamic padding is much faster than max_length)."""
    maxlen = max(len(b["input_ids"]) for b in batch)
    out = {}
    for k in ("input_ids", "attention_mask"):
        out[k] = torch.tensor([b[k] + [0 if k == "attention_mask" else pad_token_id]
                               * (maxlen - len(b[k])) for b in batch])
    out["labels"] = torch.tensor([b["labels"] for b in batch])
    return out


def predict_probs(model, ds, device, batch_size=64):
    model.eval()
    loader = DataLoader(ds, batch_size=batch_size, shuffle=False,
                        collate_fn=lambda b: collate(b, model.config.pad_token_id))
    probs = []
    with torch.no_grad():
        for batch in loader:
            batch = {k: v.to(device) for k, v in batch.items() if k != "labels"}
            with torch.autocast("cuda", enabled=device.type == "cuda"):
                logits = model(**batch).logits
            probs.append(torch.softmax(logits.float(), dim=-1)[:, 1].cpu())
    return torch.cat(probs).numpy()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="ml/data/processed/emails_clean.csv")
    ap.add_argument("--indep", default="ml/data/processed/emails_independent_test.csv")
    ap.add_argument("--version", default="email_v2_distilbert")
    ap.add_argument("--max-fpr", type=float, default=0.01)
    ap.add_argument("--epochs", type=int, default=2)
    ap.add_argument("--max-length", type=int, default=256)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr", type=float, default=2e-5)
    a = ap.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"device: {device}" + (f" ({torch.cuda.get_device_name(0)})" if device.type == "cuda" else ""))

    # Same split as train_email.py: stratified random, identical rows in tr/va/te.
    tr, va, te = make_split(a.data)

    df = pd.read_csv(a.data)
    # subject + body, separated: the model sees subject first, like a reader would
    def as_text(d):
        return ("Subject: " + d["subject"].fillna("") + "\n\n" + d["body"].fillna("")).tolist()
    texts = {k: as_text(d) for k, d in (("tr", tr), ("va", va), ("te", te))}
    y = {k: d["label"].values for k, d in (("tr", tr), ("va", va), ("te", te))}
    print(f"split sizes: train={len(tr)} val={len(va)} test={len(te)}")

    tokenizer = DistilBertTokenizerFast.from_pretrained(MODEL_NAME)
    enc = {k: EmailDataset(t, y[k], tokenizer, a.max_length) for k, t in texts.items()}

    torch.manual_seed(SEED)
    np.random.seed(SEED)
    model = DistilBertForSequenceClassification.from_pretrained(MODEL_NAME, num_labels=2)
    model.to(device)

    loader = DataLoader(enc["tr"], batch_size=a.batch_size, shuffle=True,
                        generator=torch.Generator().manual_seed(SEED),
                        collate_fn=lambda b: collate(b, tokenizer.pad_token_id))
    steps = len(loader) * a.epochs
    optim = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
    sched = get_linear_schedule_with_warmup(optim, int(0.06 * steps), steps)

    model.train()
    for epoch in range(a.epochs):
        t0, seen, loss_sum = time.perf_counter(), 0, 0.0
        for batch in loader:
            optim.zero_grad()
            batch = {k: v.to(device) for k, v in batch.items()}
            with torch.autocast("cuda", enabled=device.type == "cuda"):
                loss = model(**batch).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optim.step()
            sched.step()
            seen += len(batch["labels"])
            loss_sum += float(loss) * len(batch["labels"])
        print(f"epoch {epoch + 1}/{a.epochs}: loss={loss_sum / seen:.4f} "
              f"({time.perf_counter() - t0:.0f}s)")

    # Calibrate on validation (isotonic, same rule as every other model here) and
    # pick the threshold on validation so the false-positive rate stays about 1%.
    p_val = predict_probs(model, enc["va"], device)
    p_te = predict_probs(model, enc["te"], device)
    cal = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(p_val, y["va"])
    c_val, c_te = cal.predict(p_val), cal.predict(p_te)
    neg = np.sort(c_val[y["va"] == 0])
    thr = float(min(1.0, np.nextafter(np.quantile(neg, 1 - a.max_fpr), 1)))

    print(f"[in-source] test: PR-AUC={average_precision_score(y['te'], c_te):.4f} "
          f"precision={classification_metrics(y['te'], c_te, thr)['precision']:.4f}")
    metrics = {
        "val": classification_metrics(y["va"], c_val, thr),
        "test": classification_metrics(y["te"], c_te, thr),
        "test_pr_auc_raw": float(average_precision_score(y["te"], p_te)),
        "calibration": {
            "ece_raw": ece(y["te"], p_te), "ece_calibrated": ece(y["te"], c_te),
            "brier_raw": None, "brier_calibrated": None,
        },
        "latency_ms_per_sample": None,  # measured separately on CPU after saving
    }

    # Independent test: the held-out source, scored through the same pipeline
    ind = pd.read_csv(a.indep)
    independent = {}
    for src, d in ind.groupby("source"):
        t = as_text(d)
        p = cal.predict(predict_probs(model, EmailDataset(t, d["label"].values, tokenizer, a.max_length), device))
        yi = d["label"].values
        if yi.min() == yi.max():
            hit = float(((p >= thr).astype(int) == yi).mean())
            independent[src] = {"n": len(d), "only_class": int(yi[0]), "fraction_correct": hit}
            print(f"[independent] {src}: n={len(d)} fraction correct={hit:.4f}")
        else:
            independent[src] = classification_metrics(yi, p, thr)
            r = independent[src]
            print(f"[independent] {src}: PR-AUC={r['pr_auc']:.4f} recall={r['recall']:.4f} "
                  f"FPR={r['false_positive_rate']:.4f}")

    out = ART / a.version
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out / "model")
    tokenizer.save_pretrained(out / "model")
    joblib.dump(cal, out / "calibrator.joblib")
    (out / "config.json").write_text(json.dumps({
        "version": a.version, "model": "distilbert-base-uncased", "threshold": thr,
        "max_length": a.max_length, "epochs": a.epochs, "lr": a.lr,
        "dataset_sha256": hashlib.sha256(Path(a.data).read_bytes()).hexdigest(),
        "env": env_info(), "max_fpr_target": a.max_fpr,
        "device": str(device),
        "split": "identical stratified split as train_email.py; independent test = held-out sources",
        "calibration": "isotonic on validation, same rule as the other models",
    }, indent=2))
    (out / "metrics.json").write_text(json.dumps({
        "chosen": "distilbert",
        "split_sizes": {"train": len(tr), "val": len(va), "test": len(te)},
        "models": {"distilbert": metrics}, "independent": independent,
    }, indent=2))
    print("saved to", out)


if __name__ == "__main__":
    main()
