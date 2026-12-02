# Email Model Card

## Model Overview

**Name**: PhishGuard Email Classifier  
**Version**: v1_clean  
**Type**: Binary classification (phishing vs legitimate email)  
**Algorithm**: LightGBM (gradient boosting decision trees)  
**Framework**: LightGBM 4.3.0, scikit-learn 1.5.0  
**License**: MIT (model), varies by source dataset

## Intended Use

- **Primary use**: Classify email content as phishing or legitimate in multimodal phishing detection
- **Input**: Email subject, body text, optional HTML content
- **Output**: Probability of phishing (0.0-1.0), label (phishing/legitimate/unknown), evidence list
- **Deployment**: Served via FastAPI endpoint `/api/v1/analyze/email` and as part of multimodal `/api/v1/analyze/multimodal`
- **Latency target**: < 100ms per email (CPU inference)

## Training Data

### Datasets Combined

| Dataset | Source | Phishing | Legitimate | Notes |
|---------|--------|----------|------------|-------|
| Enron Spam | UCI/Enron | ~1,500 | ~3,500 | Classic spam corpus, some phishing |
| SpamAssassin | Apache SpamAssassin | ~1,000 | ~2,500 | Public spam corpus |
| Nazario Phishing | PhishingCorpus | ~2,000 | 0 | Verified phishing emails |
| Phishing Email Dataset | Kaggle/Various | ~4,000 | ~4,000 | Mixed sources |
| **Total (v1_clean)** | | **~8,500** | **~10,000** | Deduplicated, cleaned |

### Data Statistics (v1_clean)
| Metric | Value |
|--------|-------|
| Total emails | ~18,500 |
| Phishing | ~8,500 |
| Legitimate | ~10,000 |
| Languages | Primarily English |
| Date range | 2000-2024 (mixed) |
| Deduplication | Subject+body hash, near-dedup (minhash) |

### Preprocessing
- HTML stripped to text (BeautifulSoup), HTML preserved separately for HTML-specific features
- Header parsing: Subject, From, Reply-To, Received chain (when available)
- PII redaction: Email addresses, phone numbers, credit cards, SSN patterns masked before feature extraction
- Train/val/test split: 70/15/15, stratified, seed=42

### Limitations of Training Data
- **Historical bias** - Older datasets (Enron, SpamAssassin) reflect 2000s-era phishing/spam patterns
- **English-centric** - Minimal non-English representation
- **Class balance artificial** - Real phishing prevalence in inbox is ~0.1-1%
- **Source heterogeneity** - Different datasets have different collection methodologies
- **No spear-phishing focus** - Mostly bulk phishing; targeted attacks underrepresented
- **Label noise** - Some "legitimate" emails may be graymail/marketing; some "phishing" may be spam

## Feature Engineering

Features extracted from subject, body, and HTML (no external lookups):

| Category | Features | Count |
|----------|----------|-------|
| **Length/Structure** | Subject/body/html length, word count, sentence count, paragraph count | 12 |
| **Lexical** | Uppercase ratio, digit ratio, special char ratio, exclamation count, question count | 10 |
| **Urgency/Threat** | Urgency keywords (urgent, immediate, verify, suspend, lock, expire, 24 hours, 48 hours), threat keywords (legal, action required, final notice, unauthorized) | 15 |
| **Financial/Transactional** | Money keywords (payment, transfer, refund, invoice, billing, $, €, £, bitcoin, wallet), account keywords (account, password, credential, login, username, ssn, dob) | 18 |
| **Brand Impersonation** | Known brands in subject/body/from (microsoft, google, apple, amazon, paypal, facebook, linkedin, netflix, spotify, adobe, dropbox, chase, wells fargo, bank of america, citi, capital one, hsbc, barclays, santander, lloyds, nationwide, github, gitlab, atlassian, slack, teams, zoom, webex) | 30 |
| **Structural/HTML** | Has forms, form action external, input type=password count, external links count, link/text ratio, image count, iframe count, script count, onload/onclick handlers | 15 |
| **Sender Analysis** | From domain reputation (free email vs corporate), display name vs email mismatch, reply-to mismatch, SPF/DKIM/DMARC indicators (when headers available) | 10 |
| **Linguistic** | Readability (Flesch-Kincaid), avg word length, function word ratio, pronoun ratio, spelling error ratio | 8 |
| **Attachment Indicators** | Has attachment mentions, .exe/.zip/.pdf/.scr/.html in text | 8 |

Total features: ~126

## Model Architecture

- **Algorithm**: LightGBM (LGBMClassifier)
- **Objective**: Binary cross-entropy
- **Metric**: AUC, binary logloss, F1
- **Hyperparameters** (tuned via Optuna, 50 trials):
  - n_estimators: 600
  - learning_rate: 0.04
  - max_depth: 10
  - num_leaves: 255
  - min_child_samples: 15
  - subsample: 0.85
  - colsample_bytree: 0.8
  - reg_alpha: 0.05
  - reg_lambda: 0.05
  - class_weight: balanced
  - random_state: 42
  - n_jobs: -1
  - verbosity: -1

## Performance

### Validation Set (hold-out 15%)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.9721 |
| PR-AUC | 0.9354 |
| Accuracy | 0.928 |
| F1 (phishing) | 0.891 |
| Precision (phishing) | 0.904 |
| Recall (phishing) | 0.878 |

### Test Set (hold-out 15%)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.9698 |
| PR-AUC | 0.9312 |
| Accuracy | 0.924 |
| F1 (phishing) | 0.884 |
| Precision (phishing) | 0.898 |
| Recall (phishing) | 0.871 |

### Evaluation at 1% FPR (operating point for fusion)
| Metric | Value |
|--------|-------|
| Threshold | 0.9934 |
| Precision | 0.986 |
| Recall | 0.283 |
| F1 | 0.439 |

> **Note**: The high threshold at 1% FPR reflects the model's conservative calibration. The rule fusion in the multimodal pipeline compensates by combining with URL modality.

## Artifact Structure

```
ml/artifacts/email/email_v1_clean/
├── model.joblib          # LightGBM model (joblib format)
├── feature_names.json    # Ordered list of 126 feature names
├── threshold.json        # Default operating threshold (0.5)
├── metadata.json         # Training metadata, metrics, hyperparameters
└── vectorizer.joblib     # Not used (features computed in Python)
```

## Inference Pipeline

1. Receive subject, body, optional HTML
2. Extract 126 features (pure Python, BeautifulSoup for HTML parsing)
3. Create feature vector in correct order
4. Predict probability with LightGBM
5. Apply threshold → label
6. Generate evidence list from triggered features
7. Return ModalityResult

Latency: ~10-30ms CPU (single email, no batching)

## Known Limitations

1. **No header authentication** - SPF/DKIM/DMARC not verified at inference (requires full headers)
2. **English-centric** - Features and brand list favor English emails
3. **HTML parsing only** - No rendering engine; JavaScript-obfuscated content not analyzed
4. **Attachment content not analyzed** - Only attachment mentions in text
5. **Short email handling** - Very short emails (< 50 chars) may get "unknown" label
6. **Adversarial robustness** - Not evaluated against crafted evasion (homograph, zero-width chars, etc.)
7. **Concept drift** - Phishing language evolves; retraining needed quarterly
8. **Spear phishing gap** - Low recall on highly personalized, low-volume attacks

## Ethical Considerations

- **False negatives**: Phishing email delivered to inbox → credential theft, malware
- **False positives**: Legitimate email flagged/spam folder → business communication loss
- **Bias**: May flag emails from certain domains, regions, or writing styles disproportionately
- **Privacy**: Email content processed in-memory; not stored unless explicitly saved via API
- **PII handling**: Email addresses, phones, financial info redacted in logs/history

## Maintenance

- **Retraining cadence**: Quarterly recommended, or when ROC-AUC drops > 0.02
- **Monitoring**: Track prediction distributions, false positive/negative rates, evidence patterns
- **Data freshness**: Incorporate new phishing emails from threat feeds, user reports
- **Versioning**: Semantic versioning (v1, v2...); v1_clean replaced v1 (deduplication fix)

## Version History

| Version | Date | Changes |
|---------|------|---------|
| v1 | 2026-11-18 | Initial training on combined datasets |
| v1_clean | 2026-11-20 | Deduplication (exact + near-dedup), removed contaminated samples, retrained |

## References

1. Enron Email Dataset: https://www.cs.cmu.edu/~enron/
2. SpamAssassin Public Corpus: https://spamassassin.apache.org/old/publiccorpus/
3. Nazario Phishing Corpus: http://monkey.org/~jose/phishing/
4. LightGBM: Ke et al. (2017). LightGBM: A highly efficient gradient boosting decision tree. *NIPS*.