# PhishGuard Fusion AI - Demo Slide Outline

## Presentation Structure (10-15 minutes)

---

### Slide 1: Title Slide
**PhishGuard Fusion AI**
Multimodal Phishing Detection System

*Parth Yaduvanshi | December 2026*
*GitHub: github.com/parth1rtx/phishguard-fusion-ai*

---

### Slide 2: The Problem
**Why Multimodal Phishing Detection?**

- Phishing attacks use **multiple channels** simultaneously
  - Malicious URLs in emails
  - Fake login pages (screenshots)
  - Credential harvesting forms
- Single-modality detectors miss **cross-channel signals**
- Attackers evade single detectors by shifting tactics
- **Need**: Unified risk assessment combining all signals

---

### Slide 3: Solution Overview
**PhishGuard Fusion AI Architecture**

```
┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│   URL       │  │   Email     │  │ Screenshot  │  │ Credential  │
│  Model      │  │  Model      │  │  Rules      │  │  Rules      │
│ (LightGBM)  │  │ (LightGBM)  │  │ (Heuristics)│  │ (Heuristics)│
└──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘
       │                │                │                │
       └────────────────┼────────────────┼────────────────┘
                        ▼
              ┌─────────────────┐
              │  Fusion Engine  │
              │ (Rule-based OR) │
              └────────┬────────┘
                       ▼
              ┌─────────────────┐
              │ Risk Category   │
              │ critical/high/  │
              │ suspicious/benign│
              └─────────────────┘
```

---

### Slide 4: Tech Stack
**Production-Ready Architecture**

| Layer | Technology |
|-------|------------|
| **API** | FastAPI (async, OpenAPI, Pydantic v2) |
| **ML** | LightGBM, scikit-learn, joblib |
| **Database** | PostgreSQL + SQLAlchemy (async) + Alembic |
| **Frontend** | React 19 + TypeScript + Vite + Tailwind |
| **Proxy** | Nginx (security headers, SPA routing, API proxy) |
| **Containers** | Docker multi-stage, non-root, health checks |
| **CI/CD** | GitHub Actions (pip/apt cache, Docker build, E2E tests) |
| **Testing** | pytest (112 backend), vitest (7 frontend), 19 E2E |

---

### Slide 5: Key Security Features
**Defense in Depth**

✅ **Rate Limiting** - Per-IP, configurable (slowapi)  
✅ **Body Size Limits** - 200KB email, 1MB multipart  
✅ **Security Headers** - CSP, X-Frame-Options, no-sniff, no-store  
✅ **Log Redaction** - Query strings, bearer tokens, API keys, secrets  
✅ **URL Sanitization** - Query strings stripped from history  
✅ **API Key Auth** - Optional header-based authentication  
✅ **Non-Root Containers** - All services run as unprivileged users  
✅ **CORS Control** - Explicit allowlist via environment  
✅ **Request Tracking** - X-Request-ID for traceability  

---

### Slide 6: Model Performance
**Evaluation Results (Synthetic Pairs)**

| Model | PR-AUC | Recall @ 1% FPR | F1 @ 1% FPR |
|-------|--------|-----------------|-------------|
| URL Only | 0.942 | 0.600 | 0.745 |
| Email Only | 0.931 | 0.283 | 0.439 |
| **Rule Fusion** | **0.977** | **0.660** | **0.793** |
| Stacked LR (exp) | 0.986 | 0.793 | 0.881 |

> **Caveat**: Synthetic pairs from unrelated datasets; assumes conditional independence. Screenshot/credential not evaluated (no labeled data).

---

### Slide 7: Live Demo - URL Analysis
**Demo 1: Legitimate vs Phishing URLs**

```bash
# Legitimate
curl -X POST localhost:8000/api/v1/analyze/url \
  -d '{"url": "https://github.com/login"}'
# → benign (probability ~0.02)

# Phishing - Typosquatting
curl -X POST localhost:8000/api/v1/analyze/url \
  -d '{"url": "http://paypa1-secure.xyz/login?token=abc"}'
# → phishing (probability ~0.92)
# Evidence: suspicious_tld, brand_impersonation_paypal, typosquatting
```

**Show**: Evidence list explains *why* - actionable for analysts

---

### Slide 8: Live Demo - Email Analysis
**Demo 2: Phishing Email Detection**

```bash
curl -X POST localhost:8000/api/v1/analyze/email \
  -d '{
    "subject": "Security Alert: Verify Your Account",
    "body": "Click here: http://paypa1-security.xyz/verify"
  }'
```
**Result**: `phishing` with evidence:
- `urgency_keywords`
- `brand_impersonation_paypal`
- `external_link_mismatch`
- `credential_harvesting_form`

**Show**: HTML analysis detects forms even when text doesn't mention credentials

---

### Slide 9: Live Demo - Multimodal Fusion
**Demo 3: Combined Analysis (The Core Value)**

```bash
curl -X POST localhost:8000/api/v1/analyze/multimodal \
  -F "url=http://amaz0n-verify.xyz/signin" \
  -F "email_subject=Amazon: Unauthorized Purchase" \
  -F "email_body=We detected a $599 purchase. Cancel: http://amaz0n-verify.xyz/cancel" \
  -F "html=<html><body><a href='http://amaz0n-verify.xyz/cancel'>Cancel</a></body></html>" \
  -F "save=true"
```

**Result**: `critical` (score 0.93)
- URL: `phishing` (typosquatting, suspicious TLD)
- Email: `phishing` (urgency, brand, financial)
- Credential: `phishing` (password field in HTML form)
- Fusion: All three agree → **critical**

**Show**: Missing modalities tracked, contributing modalities listed

---

### Slide 10: Live Demo - History & Feedback
**Demo 4: Analysis History & Human-in-the-Loop**

```bash
# List recent analyses
curl localhost:8000/api/v1/analyses?limit=10

# Get full report
curl localhost:8000/api/v1/analyses/{id}/report

# Submit feedback
curl -X POST localhost:8000/api/v1/feedback \
  -d '{"analysis_id": "{id}", "rating": "correct", "comment": "Accurate detection"}'

# Stats
curl localhost:8000/api/v1/analyses/stats
```

**Show**: 
- Query strings sanitized in history (`example.com` not `example.com?token=SECRET`)
- Feedback loop for model improvement
- JSON report download for compliance/sharing

---

### Slide 11: Deployment
**One-Command Production Deploy**

```bash
# 1. Configure
cp .env.example .env
# Edit: POSTGRES_PASSWORD, PHISHGUARD_API_KEY, CORS_ORIGINS

# 2. Deploy
docker compose up -d --build

# 3. Access
# Frontend: http://localhost
# API Docs: http://localhost:8000/docs
# Health: http://localhost:8000/api/v1/health
```

**Production Checklist**:
- [ ] Strong `PHISHGUARD_API_KEY`
- [ ] Restricted `PHISHGUARD_CORS_ORIGINS`
- [ ] PostgreSQL with SSL
- [ ] TLS termination at nginx/load balancer
- [ ] Redis for distributed rate limiting
- [ ] Prometheus metrics + Grafana dashboards

---

### Slide 12: Limitations & Roadmap
**Honest Assessment**

| Limitation | Roadmap |
|------------|---------|
| No labeled screenshot/credential data | Collect labels, train CNN/ViT |
| Synthetic fusion evaluation | Real paired dataset, A/B test |
| English-centric models | Multilingual training data |
| Static models (no online learning) | Automated retraining pipeline |
| No external threat intel | VirusTotal/GSB integration |
| Single-instance only | Horizontal scaling + Redis |
| No Prometheus metrics | `/metrics` endpoint + dashboards |

---

### Slide 13: Demo Script (Run It Yourself)
**Try in 30 Seconds**

```bash
# Clone & run
git clone https://github.com/parth1rtx/phishguard-fusion-ai
cd phishguard-fusion-ai
docker compose up -d --build

# Run automated demo
python scripts/demo.py

# Or open browser
open http://localhost
```

**Sample Cases to Try**:
1. `https://github.com/login` → benign
2. `http://paypa1-secure.xyz/login` → critical
3. Phishing email with malicious link → high
4. BEC-style email (no URL) → suspicious
5. Clean URL + phishing email → suspicious (fusion test)

---

### Slide 14: Q&A / Thank You

**PhishGuard Fusion AI**
- Open source: MIT License
- GitHub: github.com/parth1rtx/phishguard-fusion-ai
- Issues/PRs welcome!

**Key Takeaways**:
1. Multimodal fusion beats single-modality detectors
2. Production-ready: Docker, CI/CD, security hardening
3. Extensible: Add modalities, swap models, scale horizontally
4. Transparent: Evidence-based decisions, not black box

---

## Appendix: Technical Deep-Dive Slides (Optional)

### A1: Fusion Logic Detail
```
Rule Fusion Algorithm:
1. Collect modality results (label, probability)
2. If any modality = phishing AND prob > 0.9 → CRITICAL
3. Else if any modality = phishing → HIGH
4. Else if ≥2 modalities = suspicious → SUSPICIOUS
5. Else if any modality = suspicious → SUSPICIOUS
6. Else → BENIGN

Score = weighted average of phishing probabilities
Weights: URL=0.35, Email=0.35, Screenshot=0.15, Credential=0.15
```

### A2: Database Schema
```sql
CREATE TABLE analyses (
    analysis_id     CHAR(32) PRIMARY KEY,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    url_host        VARCHAR(255),      -- Sanitized
    risk_category   VARCHAR(20),
    fusion_score    REAL,
    modalities_json JSONB,
    missing_modalities TEXT[],
    saved           BOOLEAN DEFAULT TRUE
);

CREATE TABLE feedback (
    id           BIGSERIAL PRIMARY KEY,
    analysis_id  CHAR(32) REFERENCES analyses ON DELETE CASCADE,
    rating       VARCHAR(10) CHECK (rating IN ('correct','incorrect','unsure')),
    comment      TEXT,
    created_at   TIMESTAMPTZ DEFAULT NOW()
);
```

### A3: CI/CD Pipeline
```yaml
jobs:
  backend:    # pytest, ruff, cached tesseract install
  frontend:   # npm ci, lint, test, build
  docker:     # Build images, docker-compose integration test
    needs: [backend, frontend]
```

---

## Speaker Notes

### Timing Guide
- Slides 1-3: 2 min (Problem/Solution)
- Slides 4-6: 3 min (Architecture/Performance)
- Slides 7-10: 5 min (Live Demos - core)
- Slides 11-12: 2 min (Deployment/Roadmap)
- Slides 13-14: 1 min (Try it/Close)
- **Total: ~13 minutes** + Q&A

### Demo Tips
- Run `docker compose up -d --build` **before** presentation
- Run `python scripts/demo.py` once to verify
- Have curl commands in terminal history (up-arrow)
- Browser open to `http://localhost` for frontend demo
- If API key enabled, add `-H "X-API-Key: $KEY"` to curl

### Anticipated Questions
1. **"Why rule fusion not ML fusion?"** - Interpretable, no training data needed, performs well at low FPR
2. **"How handle concept drift?"** - Quarterly retraining pipeline (roadmap), monitoring prediction distribution
3. **"Production scale?"** - Horizontal scaling path documented, Redis for rate limiting, model server for batching
4. **"False positive rate?"** - At 1% FPR operating point, precision >98% for both models
5. **"Screenshot model?"** - Rule-based only currently; need labeled data for ML approach

### Backup Slides
- If demo fails: Show recorded screenshots in `docs/screenshots/`
- If time short: Skip Slides 7-10 details, jump to Slide 11
- If technical audience: Add A1-A3 appendix slides