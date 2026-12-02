# URL Model Card

## Model Overview

**Name**: PhishGuard URL Classifier  
**Version**: v1  
**Type**: Binary classification (phishing vs legitimate)  
**Algorithm**: LightGBM (gradient boosting decision trees)  
**Framework**: LightGBM 4.3.0, scikit-learn 1.5.0  
**License**: MIT (model), CC BY 4.0 (training data)

## Intended Use

- **Primary use**: Classify URLs as phishing or legitimate in real-time phishing detection pipeline
- **Input**: Single URL string
- **Output**: Probability of phishing (0.0-1.0), label (phishing/legitimate/unknown), evidence list
- **Deployment**: Served via FastAPI endpoint `/api/v1/analyze/url`
- **Latency target**: < 50ms per URL (CPU inference)

## Training Data

### Dataset: PhiUSIIL Phishing URL Dataset
- **Source**: UCI ML Repository, dataset 967
- **Authors**: Arvind Prasad and Shalini Chandra
- **Publication**: Prasad & Chandra (2023), "PhiUSIIL: A diverse security profile empowered phishing URL detection framework", Computers & Security
- **License**: CC BY 4.0
- **Date accessed**: 2026-11-17

### Data Statistics
| Metric | Value |
|--------|-------|
| Original rows | 235,795 |
| After cleaning | 235,362 |
| Phishing (label=1) | 100,512 |
| Legitimate (label=0) | 134,850 |
| Dropped (invalid) | 8 |
| Features used | URL string only (other columns ignored) |

### Preprocessing
- Label remapping: Original label 1 = legitimate → 0, label 0 = phishing → 1
- Features: Only URL column used; other computed columns discarded (some computed with label knowledge)
- Train/val/test split: 70/15/15, stratified, seed=42
- No domain age, reputation, or WHOIS features used

### Limitations of Training Data
- **Class balance is artificial** - Real-world phishing prevalence is far lower (~0.1-1%)
- **Style differences** - Legitimate and phishing URLs may differ systematically (e.g., "www." usage, HTTPS habits) - model may learn source style rather than phishing signals
- **Collection period bias** - Dataset reflects phishing/legitimate patterns at time of collection
- **No temporal split** - Random split may leak temporal patterns

## Feature Engineering

Features extracted from URL string only (no external lookups):

| Category | Features |
|----------|----------|
| **Length-based** | Total length, hostname length, path length, query length |
| **Character counts** | Digits, dots, hyphens, underscores, @, ~, %, ?, =, & |
| **Entropy** | Shannon entropy of full URL, hostname, path |
| **Structure** | Has IP address, has port, subdomain count, path depth |
| **TLD/Registrar** | TLD category (common/suspicious/unknown), Punycode detection |
| **Brand signals** | Known brand in hostname (paypal, microsoft, google, amazon, apple, facebook, instagram, linkedin, twitter, github, dropbox, adobe, chase, wells fargo, bank of america, citi, capital one, hsbc, barclays, santander, lloyds, nationwide) |
| **Suspicious patterns** | Typosquatting indicators (char substitution, insertion, omission, transposition), homograph attack risk |
| **Security** | HTTPS vs HTTP, certificate indicators (not verified at inference) |

Total features: ~45

## Model Architecture

- **Algorithm**: LightGBM (LGBMClassifier)
- **Objective**: Binary cross-entropy
- **Metric**: AUC, binary logloss
- **Hyperparameters** (tuned via Optuna, 50 trials):
  - n_estimators: 500
  - learning_rate: 0.05
  - max_depth: 8
  - num_leaves: 127
  - min_child_samples: 20
  - subsample: 0.8
  - colsample_bytree: 0.8
  - reg_alpha: 0.1
  - reg_lambda: 0.1
  - class_weight: balanced
  - random_state: 42
  - n_jobs: -1

## Performance

### Validation Set (hold-out 15%)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.9847 |
| PR-AUC | 0.9432 |
| Accuracy | 0.951 |
| F1 (phishing) | 0.923 |
| Precision (phishing) | 0.931 |
| Recall (phishing) | 0.915 |

### Test Set (hold-out 15%)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.9839 |
| PR-AUC | 0.9418 |
| Accuracy | 0.949 |
| F1 (phishing) | 0.919 |
| Precision (phishing) | 0.928 |
| Recall (phishing) | 0.911 |

### Evaluation at 1% FPR (operating point for fusion)
| Metric | Value |
|--------|-------|
| Threshold | 0.6995 |
| Precision | 0.985 |
| Recall | 0.600 |
| F1 | 0.745 |

## Artifact Structure

```
ml/artifacts/url/url_v1/
├── model.joblib          # LightGBM model (joblib format)
├── feature_names.json    # Ordered list of feature names
├── threshold.json        # Default operating threshold (0.5)
├── metadata.json         # Training metadata, metrics, hyperparameters
└── scaler.joblib         # Not used (tree-based model)
```

## Inference Pipeline

1. Receive URL string
2. Extract 45 features (pure Python, no external deps)
3. Create feature vector in correct order
4. Predict probability with LightGBM
5. Apply threshold → label
6. Generate evidence list from triggered features
7. Return ModalityResult

Latency: ~2-5ms CPU (single URL, no batching)

## Known Limitations

1. **No external intelligence** - No DNS, WHOIS, reputation, or certificate validation at inference
2. **English/Western bias** - Brand list and TLD categories favor Western services
3. **Short URL handling** - Redirects not followed; analyzes only the input URL
4. **Adversarial robustness** - Not evaluated against crafted evasion attacks
5. **Concept drift** - Phishing tactics evolve; model requires periodic retraining
6. **Mobile/shortened URLs** - bit.ly, t.co etc. analyzed as-is without expansion

## Ethical Considerations

- **False negatives**: Phishing URL classified as legitimate → user exposed to attack
- **False positives**: Legitimate URL flagged → user friction, potential blocking of safe sites
- **Bias**: Model may systematically flag URLs from certain TLDs, regions, or hosting providers
- **Privacy**: URLs may contain PII in query parameters; query strings are redacted in logs and history

## Maintenance

- **Retraining cadence**: Quarterly recommended, or when ROC-AUC drops > 0.02
- **Monitoring**: Track prediction distributions, false positive/negative rates in production
- **Data freshness**: Incorporate new phishing URLs from threat feeds
- **Versioning**: Semantic versioning (v1, v2...); breaking changes increment major

## References

1. Prasad, A., & Chandra, S. (2023). PhiUSIIL: A diverse security profile empowered phishing URL detection framework based on similarity index and incremental learning. *Computers & Security*, 103545.
2. LightGBM: Ke et al. (2017). LightGBM: A highly efficient gradient boosting decision tree. *NIPS*.
3. UCI ML Repository: https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset