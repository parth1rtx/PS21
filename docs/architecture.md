# PhishGuard Fusion AI - Architecture Documentation

## System Overview

PhishGuard Fusion AI is a multimodal phishing detection system that analyzes URLs, email content, screenshots, and credential fields to produce a unified risk assessment. The system is designed as a containerized microservices architecture with clear separation of concerns.

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                            EXTERNAL CLIENTS                                   │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   Browser   │  │   Mobile    │  │   API       │  │   CLI/      │         │
│  │   (React)   │  │   App       │  │   Consumer  │  │   Scripts   │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
└─────────┼────────────────┼────────────────┼────────────────┼────────────────┘
          │                │                │                │
          ▼                ▼                ▼                ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           NGINX REVERSE PROXY (Port 80)                      │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │  • TLS termination (prod)                                           │    │
│  │  • Static asset serving (React build)                               │    │
│  │  • SPA routing (fallback to index.html)                             │    │
│  │  • API proxy to backend (/api/* → backend:8000)                     │    │
│  │  • Security headers, gzip, caching                                  │    │
│  │  • Rate limiting (optional, backup to app-level)                    │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         FASTAPI BACKEND (Port 8000)                          │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │  API Layer (app/api/)                                               │    │
│  │  ├─ /analyze/url          → URLModalityService                      │    │
│  │  ├─ /analyze/email        → EmailModalityService                    │    │
│  │  ├─ /analyze/multimodal   → FusionService                           │    │
│  │  ├─ /analyses/*           → HistoryService                          │    │
│  │  ├─ /feedback             → FeedbackService                         │    │
│  │  ├─ /evaluation           → EvaluationService                       │    │
│  │  └─ /health               → HealthService                           │    │
│  ├─────────────────────────────────────────────────────────────────────┤    │
│  │  Core Services (app/services/)                                      │    │
│  │  ├─ URLModalityService     → LightGBM URL model                     │    │
│  │  ├─ EmailModalityService   → LightGBM Email model                   │    │
│  │  ├─ ScreenshotService      → Rule-based visual analysis             │    │
│  │  ├─ CredentialService      → Rule-based form analysis               │    │
│  │  ├─ FusionService          → Rule fusion (OR + confidence)          │    │
│  │  ├─ HistoryService         → CRUD + pagination + stats              │    │
│  │  ├─ FeedbackService        → Rating storage + validation            │    │
│  │  └─ EvaluationService      → Metrics computation                    │    │
│  ├─────────────────────────────────────────────────────────────────────┤    │
│  │  Infrastructure (app/core/)                                         │    │
│  │  ├─ config.py              → Pydantic Settings (env-based)          │    │
│  │  ├─ database.py            → SQLAlchemy async engine + session      │    │
│  │  ├─ security.py            → Rate limiting, API key, body limits    │    │
│  │  ├─ logging_redaction.py   → Structured logging + PII redaction     │    │
│  │  └─ middleware.py         → Request ID, CORS, security headers      │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
            ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
            │  PostgreSQL │ │ ML Models   │ │  File       │
            │  (History,  │ │ (Read-only  │ │  Storage    │
            │   Feedback, │ │  mounted    │ │  (Screens-  │
            │   Stats)    │ │  at /app/ml)│ │   hots)     │
            └─────────────┘ └─────────────┘ └─────────────┘
```

## Component Details

### 1. Frontend (React + TypeScript + Vite)

**Location**: `frontend/`

**Responsibilities**:
- Single-page application for phishing analysis
- Form inputs for URL, email, screenshot, HTML
- Results visualization with risk category, modality breakdown, evidence
- History view with pagination, filtering, detail drill-down
- Feedback submission (correct/incorrect/unsure)
- Report download (JSON)

**Key Technologies**:
- React 19 with hooks
- TypeScript for type safety
- Vite for dev server and build
- Tailwind CSS for styling
- Axios for API communication
- React Router for SPA navigation

**Production Build**: Nginx serves static assets from `dist/`

### 2. Nginx Reverse Proxy

**Location**: `frontend/nginx.conf` (mounted in frontend container)

**Configuration Highlights**:
```nginx
# Security headers on all responses
add_header X-Content-Type-Options nosniff;
add_header X-Frame-Options DENY;
add_header Referrer-Policy no-referrer;
add_header Cache-Control "no-store";

# API proxy to backend
location /api/ {
    proxy_pass http://backend:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
}

# SPA routing fallback
location / {
    try_files $uri $uri/ /index.html;
}

# Static asset caching (1 year, immutable)
location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2)$ {
    expires 1y;
    add_header Cache-Control "public, immutable";
}
```

**Health Check**: `wget --spider http://127.0.0.1/`

### 3. Backend (FastAPI)

**Location**: `backend/app/`

#### 3.1 API Layer (`app/api/`)

| Module | Endpoints | Responsibility |
|--------|-----------|----------------|
| `analyze.py` | `/analyze/url`, `/analyze/email`, `/analyze/multimodal` | Request validation, modality routing, response formatting |
| `history.py` | `/analyses*`, `/analyses/{id}/report` | CRUD for analysis history, pagination, stats |
| `feedback.py` | `/feedback` | Rating submission, validation |
| `evaluation.py` | `/evaluation` | Model metrics exposition |
| `health.py` | `/health` | Liveness/readiness probe |

#### 3.2 Services (`app/services/`)

**URLModalityService**
- Loads LightGBM model from `PHISHGUARD_URL_MODEL_DIR`
- Extracts 45 URL features (pure Python)
- Returns `ModalityResult` with probability, label, evidence

**EmailModalityService**
- Loads LightGBM model from `PHISHGUARD_EMAIL_MODEL_DIR`
- Extracts 126 features from subject/body/HTML
- Returns `ModalityResult`

**ScreenshotService** (Rule-based)
- Accepts image upload (PNG/JPEG)
- Rules: brand logo detection (template matching), login form detection, suspicious popup patterns, favicon mismatch
- Returns `ModalityResult` with `unknown` label if no rules trigger

**CredentialService** (Rule-based)
- Parses HTML for `<form>` elements
- Detects: password fields, credential-like field names (username, email, ssn, dob, card), external form actions, autocomplete=off on sensitive fields
- Returns `ModalityResult`

**FusionService**
- Combines modality results using calibrated rule fusion:
  - If any modality = `phishing` with high confidence (>0.9) → `critical`
  - If any modality = `phishing` → `high`
  - If multiple `suspicious` → `suspicious`
  - If all `legitimate`/`unknown` → `benign`
- Outputs `FusionResult` with risk_category, score, missing_modalities, contributing_modalities

**HistoryService**
- SQLAlchemy ORM models: `Analysis`, `Feedback`
- Pagination, filtering by category, date range
- Stats aggregation (counts by category)
- URL sanitization (query string removal) on save

**FeedbackService**
- Validates rating enum: `correct`, `incorrect`, `unsure`
- Links to existing analysis
- Prevents duplicate feedback (one per analysis)

**EvaluationService**
- Loads precomputed metrics from `ml/artifacts/fusion/ablation.json`
- Returns structured metrics for URL, email, fusion

#### 3.3 Core Infrastructure (`app/core/`)

**config.py** - Pydantic `BaseSettings`
- All config via environment variables
- Type validation, defaults
- Computed properties (database URL)

**database.py** - Async SQLAlchemy
- `AsyncEngine` + `async_sessionmaker`
- `get_db()` dependency for FastAPI
- `init_db()` creates tables (Alembic for migrations)

**security.py**
- `RateLimiter` using `slowapi` (Redis-backed in prod, in-memory dev)
- `APIKeyAuth` optional header validation
- `BodySizeLimit` middleware (200KB email, 1MB multipart)

**logging_redaction.py**
- Structured JSON logging
- Redaction patterns: URL query params, Bearer tokens, API keys, secrets (password, token, secret, key=value)
- No email redaction (removed per design decision)

**middleware.py**
- Request ID generation (`X-Request-ID`)
- Security headers middleware
- CORS configuration

### 4. Database (PostgreSQL)

**Schema** (Alembic migrations in `alembic/`):

```sql
-- Analysis history
CREATE TABLE analyses (
    analysis_id       CHAR(32) PRIMARY KEY,  -- UUID hex
    created_at        TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    url_host          VARCHAR(255),          -- Sanitized (no query string)
    risk_category     VARCHAR(20),           -- critical|high|suspicious|benign
    fusion_score      REAL,
    modalities_json   JSONB,                 -- Full modality results
    missing_modalities TEXT[],               -- Array of missing modality names
    saved             BOOLEAN DEFAULT TRUE
);

-- Feedback on analyses
CREATE TABLE feedback (
    id           BIGSERIAL PRIMARY KEY,
    analysis_id  CHAR(32) REFERENCES analyses(analysis_id) ON DELETE CASCADE,
    rating       VARCHAR(10) CHECK (rating IN ('correct','incorrect','unsure')),
    comment      TEXT,
    created_at   TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Indexes
CREATE INDEX idx_analyses_created_at ON analyses(created_at DESC);
CREATE INDEX idx_analyses_risk_category ON analyses(risk_category);
CREATE INDEX idx_feedback_analysis_id ON feedback(analysis_id);
```

**Connection**: `postgresql+psycopg://user:pass@host:5432/db`

**Pooling**: SQLAlchemy async pool (default 5+10 overflow)

### 5. ML Models

**Storage**: `ml/artifacts/` (gitignored, mounted read-only in containers)

```
ml/artifacts/
├── url/
│   └── url_v1/              # Current production URL model
│       ├── model.joblib
│       ├── feature_names.json
│       ├── threshold.json
│       └── metadata.json
├── email/
│   └── email_v1_clean/      # Current production email model
│       ├── model.joblib
│       ├── feature_names.json
│       ├── threshold.json
│       └── metadata.json
└── fusion/
    └── ablation.json        # Precomputed fusion evaluation metrics
```

**Loading**: Models loaded at startup via `PHISHGUARD_URL_MODEL_DIR` and `PHISHGUARD_EMAIL_MODEL_DIR` env vars

**Inference**: Pure CPU, no GPU required, no external model server

### 6. Containerization

#### Backend Dockerfile (`backend/Dockerfile`)
- **Base**: `python:3.11-slim`
- **System deps**: tesseract-ocr, libtesseract-dev, gcc, libpq-dev
- **Python deps**: requirements.txt + requirements-ml.txt
- **Non-root user**: `appuser` (UID 1000)
- **Health check**: HTTP GET `/api/v1/health`
- **Port**: 8000

#### Frontend Dockerfile (`frontend/Dockerfile`)
- **Builder stage**: `node:22-alpine` → `npm ci` → `npm run build`
- **Production stage**: `nginx:alpine` → copy `dist/` + `nginx.conf`
- **Non-root**: nginx runs as `nginx` user
- **Health check**: `wget --spider http://127.0.0.1/`
- **Port**: 80

#### Docker Compose (`docker-compose.yml`)

```yaml
services:
  postgres:
    image: postgres:16-alpine
    healthcheck: pg_isready
    volumes: postgres_data:/var/lib/postgresql/data
    ports: "5432:5432"

  backend:
    build: ./backend
    environment: PHISHGUARD_DATABASE_URL, CORS, rate limits, API key, model dirs
    ports: "8000:8000"
    depends_on: postgres (condition: service_healthy)
    volumes: ./ml:/app/ml:ro

  frontend:
    build: ./frontend
    ports: "80:80"
    depends_on: backend
```

**Network**: `phishguard-network` (bridge)

**Volumes**: `postgres_data` (persistent)

## Data Flow

### Multimodal Analysis Request

```
1. Client → POST /api/v1/analyze/multimodal (multipart/form-data)
           Fields: url, email_subject, email_body, html, screenshot, save

2. Nginx → Proxy to backend:8000

3. FastAPI → Request validation (Pydantic)
           → Rate limit check (PHISHGUARD_RATE_LIMIT_ANALYZE)
           → Body size check (1MB multipart)

4. FusionService.analyze()
   ├─ URL provided?     → URLModalityService.predict(url)
   ├─ Email provided?   → EmailModalityService.predict(subject, body, html)
   ├─ Screenshot?       → ScreenshotService.analyze(file)
   ├─ HTML provided?    → CredentialService.analyze(html)
   └─ FusionService.fuse(modality_results)

5. If save=true:
   ├─ Sanitize URL (strip query string)
   ├─ Insert Analysis record
   └─ Return analysis_id in response

6. Response → AnalysisReport (fusion + modalities + analysis_id + saved)
```

### History Retrieval

```
1. Client → GET /api/v1/analyses?limit=20&offset=0&category=phishing

2. HistoryService.list_analyses()
   → SQLAlchemy query with filters, pagination
   → Returns PaginatedResponse[AnalysisSummary]

3. Response → { items: [...], total, limit, offset }
```

## Security Architecture

### Defense in Depth

| Layer | Controls |
|-------|----------|
| **Network** | Docker network isolation, no direct DB access from outside |
| **Container** | Non-root users, read-only model mounts, health checks |
| **Application** | Rate limiting, body size limits, input validation (Pydantic) |
| **Transport** | Nginx TLS termination (prod), security headers |
| **Data** | URL sanitization, log redaction, PII masking |
| **Auth** | Optional API key (header), CORS allowlist |

### Threat Model

| Threat | Mitigation |
|--------|------------|
| DoS via large requests | Body size limits (200KB/1MB), rate limiting |
| DoS via model inference | Rate limiting per IP, async inference |
| PII leakage in logs | Structured logging with redaction patterns |
| PII in history | URL query string stripping on save |
| Model extraction | Rate limiting, no batch endpoints, no confidence calibration exposure |
| Container escape | Non-root, minimal base images, no unnecessary caps |
| SQL injection | SQLAlchemy ORM, parameterized queries |
| XSS | React auto-escaping, CSP via nginx headers |
| CSRF | API is stateless (no cookies), CORS restricted |

## Scalability Considerations

### Current (Single Instance)
- Backend: Single FastAPI process (uvicorn workers=1)
- Database: Single PostgreSQL instance
- Frontend: Single nginx instance
- Models: Loaded in memory per backend process

### Horizontal Scaling Path
1. **Backend**: Multiple replicas behind load balancer
   - Shared PostgreSQL (connection pooling via PgBouncer)
   - Shared model artifacts (read-only volume or init container)
   - Rate limiting → Redis-backed (slowapi supports Redis)
   - Session affinity not required (stateless)

2. **Database**: Read replicas for history queries, primary for writes
   - Connection pooling essential

3. **Frontend**: Static assets → CDN, nginx → multiple replicas

4. **ML Inference**: Model server (Triton/TorchServe) for batching/GPU
   - Current: In-process LightGBM (fast enough for CPU)

## Observability

### Logging
- Structured JSON to stdout (Docker/container friendly)
- Fields: timestamp, level, logger, message, request_id, user_ip, path, method
- Redacted: query strings, bearer tokens, API keys, secrets

### Metrics (Future)
- Prometheus `/metrics` endpoint
- Key metrics: request latency, rate limit hits, prediction distribution, error rates
- Histogram buckets for analyze endpoint latency

### Health Checks
- `/api/v1/health` → { status, version, time, db_connected }
- Docker HEALTHCHECK uses this endpoint
- Kubernetes-ready liveness/readiness probes

## Deployment Topology

### Development
```
localhost:5173 (Vite dev) → localhost:8000 (uvicorn reload)
SQLite database (file)
```

### Staging/Production (Docker Compose)
```
Client → :80 (nginx) → :8000 (backend) → PostgreSQL
                          → ml/artifacts (read-only)
```

### Kubernetes (Future)
- Deployment: backend (HPA), frontend (HPA), postgres (StatefulSet)
- Service: ClusterIP for backend, LoadBalancer for nginx
- ConfigMap: nginx.conf, env vars (non-secret)
- Secret: POSTGRES_PASSWORD, PHISHGUARD_API_KEY
- PVC: postgres-data, ml-artifacts
- Ingress: TLS, rate limiting, WAF

## Development Workflow

### Local Development
```bash
# Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt -r requirements-ml.txt
cp ../.env.example ../.env
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev  # http://localhost:5173

# Database (optional, for full stack)
docker compose up -d postgres
```

### Testing
```bash
# Backend unit/integration (112 tests)
pytest -q

# Frontend unit (7 tests)
cd frontend && npm test

# E2E (19 tests)
pytest tests/e2e/ -v

# Linting
ruff check backend tests
cd frontend && npm run lint
```

### Migrations
```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```

### Building Images
```bash
docker build -f backend/Dockerfile -t phishguard-backend:local .
docker build -f frontend/Dockerfile -t phishguard-frontend:local .
docker compose up -d --build
```

## Future Enhancements

1. **Model Serving**: Move to Triton/TorchServe for batching, GPU, model versioning
2. **Async Processing**: Celery + Redis for long-running analyses (screenshots)
3. **Real-time Updates**: WebSocket for analysis progress, Server-Sent Events for history
4. **Advanced Fusion**: Stacked LR / neural fusion (currently experiment-only)
5. **Active Learning**: Feedback loop for model retraining
6. **Threat Intel Integration**: URL reputation APIs, feed ingestion
7. **Multi-tenancy**: Organization/workspace isolation, RBAC
8. **Audit Logging**: Immutable audit trail for compliance