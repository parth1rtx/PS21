# PhishGuard Fusion AI

**Multimodal phishing detection system** combining URL analysis, email content analysis, screenshot inspection, and credential field detection into a unified risk assessment.

## Overview

PhishGuard Fusion AI detects phishing attempts by analyzing multiple modalities simultaneously:

- **URL Analysis** - LightGBM model trained on 235K+ URLs from the PhiUSIIL dataset
- **Email Analysis** - LightGBM model on phishing email corpus with lexical/semantic features
- **Screenshot Analysis** - Rule-based visual inspection (brand logo detection, login forms, suspicious popups)
- **Credential Detection** - Rule-based HTML form analysis for password/credential harvesting

The **fusion engine** combines modality scores using a calibrated rule-based approach (OR logic with confidence weighting) to produce a final risk category: `critical`, `high`, `suspicious`, or `benign`.

## Quick Start (Docker — Recommended)

### Prerequisites

- **Docker Desktop** (Windows/Mac) or **Docker Engine + Docker Compose** (Linux)
  - Download: https://www.docker.com/products/docker-desktop/
  - Verify: `docker --version` and `docker compose version`
- **Git** — https://git-scm.com/
- **Free ports**: 80 (frontend), 8000 (backend), 5432 (postgres)

### Step-by-Step Setup

#### 1. Clone the Repository

```bash
git clone https://github.com/parth1rtx/PS21.git
cd PS21
```

#### 2. Configure Environment Variables

```bash
# Copy the example environment file
cp .env.example .env
```

Edit `.env` if needed (defaults work for local development):

| Variable | Description | Default |
|----------|-------------|---------|
| `POSTGRES_USER` | Database user | `phishguard` |
| `POSTGRES_PASSWORD` | Database password | `changeme` |
| `POSTGRES_DB` | Database name | `phishguard` |
| `PHISHGUARD_CORS_ORIGINS` | Allowed CORS origins | `http://localhost:5173,http://localhost:80` |
| `PHISHGUARD_RATE_LIMIT_ANALYZE` | Requests/min for analyze endpoints | `20` |
| `PHISHGUARD_RATE_LIMIT_OTHER` | Requests/min for other endpoints | `120` |
| `PHISHGUARD_API_KEY` | Optional API key for auth | (disabled) |

#### 3. Build and Start All Services

```bash
docker compose up --build -d
```

This will:
- Pull base images (postgres, python, node, nginx)
- Build backend and frontend images
- Start PostgreSQL, backend API, and frontend web server

> **First run takes 5–10 minutes** while dependencies download. Subsequent starts are much faster.

#### 4. Verify Services Are Running

```bash
docker ps
```

You should see 3 containers, all with status `Up`:

| Container | Port | Health |
|-----------|------|--------|
| `phishguard-postgres` | 5432 | healthy |
| `phishguard-backend` | 8000 | healthy |
| `phishguard-frontend` | 80 | healthy |

#### 5. Test the Application

```bash
# Backend health check
curl http://localhost:8000/api/v1/health
# Expected: {"status":"ok","version":"0.1.0","time":"..."}

# Test URL analysis
curl -X POST http://localhost:8000/api/v1/analyze/url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://github.com/login"}'
```

#### 6. Access the Application

| Service | URL |
|---------|-----|
| Frontend UI | http://localhost |
| Backend API | http://localhost:8000 |
| API Documentation (Swagger) | http://localhost:8000/docs |
| API Documentation (ReDoc) | http://localhost:8000/redoc |

### Troubleshooting

#### Docker build fails or services won't start
```bash
# Clean rebuild from scratch
docker compose down --rmi all
docker system prune -f
docker compose up --build -d
```

#### Port already in use
Change the ports in `docker-compose.yml`:
```yaml
ports:
  - "8080:80"     # frontend (instead of 80:80)
  - "8001:8000"   # backend (instead of 8000:8000)
```

#### Backend crashes with "ModuleNotFoundError"
The `backend/requirements.txt` file must exist and be up to date. Rebuild:
```bash
docker compose build backend --no-cache
docker compose up -d
```

#### Check logs for errors
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f postgres
```

### Stopping and Restarting

```bash
# Stop all services (preserves data)
docker compose stop

# Start again
docker compose start

# Stop and remove containers (preserves volumes)
docker compose down

# Stop, remove containers AND images
docker compose down --rmi all
```

### Local Development (Without Docker)

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Linux/Mac
# venv\Scripts\activate        # Windows

pip install -r requirements.txt
cp ../.env.example ../.env
uvicorn app.main:app --reload --port 8000
```

#### Frontend (separate terminal)
```bash
cd frontend
npm install
npm run dev                      # Runs on http://localhost:5173
```

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Frontend  │────▶│  Nginx      │────▶│  Backend    │────▶│  PostgreSQL │
│  (React)    │     │  (Proxy)    │     │  (FastAPI)  │     │  (History)  │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
                           │                    │
                           │              ┌─────┴─────┐
                           │              ▼           ▼
                           │       ┌─────────┐ ┌─────────┐
                           │       │  URL    │ │ Email   │
                           │       │ Model   │ │ Model   │
                           │       └─────────┘ └─────────┘
                           │              │           │
                           └──────────────┼───────────┘
                                          ▼
                                   ┌─────────────┐
                                   │   Fusion    │
                                   │   Engine    │
                                   └─────────────┘
                                          │
                              ┌───────────┼───────────┐
                              ▼           ▼           ▼
                         ┌─────────┐ ┌─────────┐ ┌─────────┐
                         │Screen-  │ │Creden-  │ │ History │
                         │ shot    │ │ tial    │ │ & Feed- │
                         │ Rules   │ │ Rules   │ │ back    │
                         └─────────┘ └─────────┘ └─────────┘
```

### Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | FastAPI, SQLAlchemy, Alembic, Pydantic |
| ML | LightGBM, scikit-learn, joblib |
| Database | PostgreSQL (prod), SQLite (dev) |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS |
| Proxy | Nginx (production) |
| CI/CD | GitHub Actions |
| Containerization | Docker, Docker Compose |

## API Reference

### Base URL
```
http://localhost:8000/api/v1
```

### Endpoints

#### Health Check
```
GET /health
```
Returns service status, version, and timestamp.

#### Analysis Endpoints

**Analyze URL only**
```
POST /analyze/url
Content-Type: application/json

{
  "url": "http://example.com/login"
}
```

**Analyze Email only**
```
POST /analyze/email
Content-Type: application/json

{
  "subject": "Urgent: Account Security",
  "body": "Click here to verify: http://phishy-site.com/login"
}
```

**Multimodal Analysis (all modalities)**
```
POST /analyze/multimodal
Content-Type: multipart/form-data

Fields:
- url (optional): URL to analyze
- email_subject (optional): Email subject
- email_body (optional): Email body text
- html (optional): Email HTML content
- screenshot (optional): Screenshot file upload
- save (optional): "true" to save to history
```

#### History Endpoints

```
GET /analyses?limit=20&offset=0&category=phishing
GET /analyses/{analysis_id}
GET /analyses/{analysis_id}/report
DELETE /analyses/{analysis_id}
GET /analyses/stats
```

#### Feedback
```
POST /feedback
{
  "analysis_id": "...",
  "rating": "correct|incorrect|unsure",
  "comment": "Optional comment"
}
```

#### Evaluation
```
GET /evaluation
```
Returns model performance metrics (PR-AUC, F1, recall at 1% FPR).

### Response Format

**ModalityResult** (individual endpoints):
```json
{
  "modality": "url|email|screenshot|credential",
  "label": "phishing|legitimate|unknown",
  "probability": 0.85,
  "evidence": ["suspicious_tld", "brand_impersonation"],
  "processing_time_ms": 12
}
```

**AnalysisReport** (multimodal):
```json
{
  "analysis_id": "uuid",
  "saved": true,
  "url": {...},
  "email": {...},
  "screenshot": {...},
  "credential": {...},
  "fusion": {
    "risk_category": "critical|high|suspicious|benign",
    "score": 0.87,
    "missing_modalities": ["screenshot", "credential"],
    "contributing_modalities": ["url", "email"]
  }
}
```

## Configuration

Environment variables (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| `POSTGRES_USER` | Database user | `phishguard` |
| `POSTGRES_PASSWORD` | Database password | `changeme` |
| `POSTGRES_DB` | Database name | `phishguard` |
| `PHISHGUARD_CORS_ORIGINS` | Allowed CORS origins | `http://localhost:5173,http://localhost:80` |
| `PHISHGUARD_RATE_LIMIT_ANALYZE` | Requests/min for analyze endpoints | `20` |
| `PHISHGUARD_RATE_LIMIT_OTHER` | Requests/min for other endpoints | `120` |
| `PHISHGUARD_API_KEY` | Optional API key for auth | (disabled) |
| `PHISHGUARD_URL_MODEL_DIR` | Path to URL model artifacts | `/app/ml/artifacts/url` |
| `PHISHGUARD_EMAIL_MODEL_DIR` | Path to Email model artifacts | `/app/ml/artifacts/email` |

## Security Features

- **Rate Limiting**: Per-IP limits on analyze endpoints (configurable)
- **Body Size Limits**: 200KB max for email body, 1MB for multipart
- **Security Headers**: `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store`
- **Request ID Tracking**: `X-Request-ID` header for traceability
- **Log Redaction**: URLs query params, bearer tokens, API keys, secrets redacted from logs
- **URL Sanitization**: Query strings stripped from stored history
- **API Key Auth**: Optional header-based authentication
- **Non-root Containers**: Docker images run as unprivileged users
- **CORS**: Configurable allowed origins

## Model Cards

See [`docs/model_cards/`](docs/model_cards/) for detailed model documentation:
- [URL Model](docs/model_cards/url_model.md)
- [Email Model](docs/model_cards/email_model.md)

### Current Performance (Synthetic Pairs Evaluation)

| Model | PR-AUC | Recall @ 1% FPR | F1 |
|-------|--------|-----------------|-----|
| URL Only | 0.892 | 0.600 | 0.745 |
| Email Only | 0.949 | 0.283 | 0.439 |
| **Rule Fusion** | **0.977** | **0.660** | **0.793** |
| Stacked LR (experiment) | 0.986 | 0.793 | 0.881 |

> **Caveat**: Evaluation uses synthetic pairs (URLs and emails paired by label from unrelated datasets). This assumes conditional independence and may favor fusion. Screenshot and credential modules lack labeled data and are not evaluated.

## Testing

```bash
# Backend tests (112 tests)
cd backend && pytest -q

# Frontend tests (7 tests)
cd frontend && npm test

# E2E tests (19 tests)
pytest tests/e2e/ -v

# Linting
ruff check backend tests
cd frontend && npm run lint
```

## Development

### Project Structure
```
phishguard-fusion-ai/
├── backend/           # FastAPI application
│   ├── app/
│   │   ├── api/       # Routes
│   │   ├── core/      # Config, security, logging
│   │   ├── db/        # Database models, session
│   │   ├── schemas/   # Pydantic models
│   │   └── services/  # Business logic, ML inference
│   ├── alembic/       # Migrations
│   └── Dockerfile
├── frontend/          # React + TypeScript + Vite
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── types/
│   ├── nginx.conf
│   └── Dockerfile
├── ml/                # Model artifacts (gitignored large files)
├── tests/
│   ├── backend/
│   └── e2e/
├── docs/
├── docker-compose.yml
├── .env.example
└── README.md
```

### Database Migrations
```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

## Demo

### Safe Sample Cases

1. **Legitimate login page**
   - URL: `https://github.com/login`
   - Expected: `benign`

2. **Phishing URL (typosquatting)**
   - URL: `http://paypa1-secure.xyz/login?token=abc`
   - Expected: `critical` or `high`

3. **Phishing email with link**
   - Subject: "Security Alert: Verify Your Account"
   - Body: "Click here: http://paypa1-secure.xyz/login"
   - Expected: `high` or `critical`

4. **Suspicious email, no URL**
   - Subject: "Urgent: Payment Required"
   - Body: "Please send $500 to account 12345 immediately"
   - Expected: `suspicious`

5. **Multimodal: clean URL + phishing email**
   - URL: `https://example.com`
   - Email: phishing content
   - Expected: `suspicious` (fusion weighs both)

### Run Demo
```bash
docker compose up -d --build
# Open http://localhost
# Try the sample cases above
```

## Limitations

- **No real screenshot/credential evaluation** - Rule-based only, no labeled data
- **Synthetic fusion evaluation** - Pairs constructed from unrelated datasets
- **English-centric** - Models trained primarily on English content
- **Static models** - No online learning; requires retraining for new threats
- **Single-page email analysis** - Long email threads not fully supported
- **No attachment analysis** - PDF/Office files not processed

## License

MIT License - see LICENSE file for details.

## Citation

If you use PhishGuard Fusion AI in research, please cite:
- PhiUSIIL dataset: Prasad & Chandra (2023), Computers & Security
- PhishGuard Fusion AI: [This repository]

---

**Built for security research and education. Not a substitute for production security infrastructure.**