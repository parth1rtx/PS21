# PhishGuard Fusion AI - Security & Limitations

## Security Features

### Application-Level Security

#### Rate Limiting
- **Implementation**: `slowapi` with in-memory storage (dev) / Redis (prod)
- **Limits**: Configurable per-endpoint group via environment variables
- **Scope**: Per-client IP address
- **Headers**: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`
- **Response on limit**: 429 with `Retry-After` header

#### Body Size Limits
- **Email body (JSON)**: 200 KB max (`email_body` field)
- **Multipart upload**: 1 MB total
- **Implementation**: Custom ASGI middleware + FastAPI `File`/`Form` limits
- **Response on exceed**: 413 `BODY_TOO_LARGE`

#### Input Validation
- **Framework**: Pydantic v2 models for all request bodies
- **URL validation**: RFC 3986 compliant, scheme restricted to HTTP/HTTPS
- **Email validation**: Length limits, required fields
- **File upload**: MIME type validation (image/png, image/jpeg), size limit

#### Security Headers (All Responses)
| Header | Value | Purpose |
|--------|-------|---------|
| `X-Content-Type-Options` | `nosniff` | Prevent MIME sniffing |
| `X-Frame-Options` | `DENY` | Prevent clickjacking |
| `Referrer-Policy` | `no-referrer` | No referrer leakage |
| `Cache-Control` | `no-store` | Prevent caching of sensitive responses |
| `Content-Security-Policy` | `default-src 'self'` (nginx) | XSS mitigation |

#### CORS Configuration
- **Controlled by**: `PHISHGUARD_CORS_ORIGINS` (comma-separated)
- **Default**: `http://localhost:5173,http://localhost:80`
- **Credentials**: Allowed (`Access-Control-Allow-Credentials: true`)
- **Methods**: `GET, POST, PUT, DELETE, OPTIONS`
- **Headers**: `Content-Type, X-API-Key, X-Request-ID`

#### Request Tracking
- **Header**: `X-Request-ID` (UUID v4)
- **Generated**: Per request in middleware
- **Logged**: In structured JSON logs
- **Returned**: In all responses for debugging

#### API Key Authentication (Optional)
- **Enabled when**: `PHISHGUARD_API_KEY` environment variable set
- **Header**: `X-API-Key`
- **Scope**: All `/api/v1/*` endpoints except `/health`
- **Validation**: Constant-time comparison

### Data Protection

#### Log Redaction
**Redacted patterns** (replaced with `[REDACTED]`):
- URL query strings: `?token=abc&key=value` → `?[REDACTED]`
- Bearer tokens: `Authorization: Bearer xyz` → `Authorization: Bearer [REDACTED]`
- API keys in headers/body: `X-API-Key: secret` → `X-API-Key: [REDACTED]`
- Secrets in JSON: `"password": "xyz"`, `"api_key": "xyz"`, `"secret": "xyz"` → `[REDACTED]`
- Generic key=value patterns in query strings

**NOT redacted** (by design):
- Email addresses (removed from redaction per requirements)
- Full URLs in request bodies (only query strings redacted)

#### URL Sanitization in History
- **On save**: Query strings stripped from URLs before database storage
- **Stored**: Only hostname (`url_host` column)
- **Example**: `http://example.com/login?token=SECRET&user=admin` → `example.com`
- **Applies to**: Analysis list, detail, and report download

#### PII Handling
- **Email content**: Processed in-memory only, not logged
- **Feedback comments**: Stored as-provided (user-submitted)
- **Database**: No encryption at rest (PostgreSQL default); consider TDE for production
- **Model artifacts**: Read-only mount, no training data in container

### Container Security

#### Non-Root Users
| Container | User | UID | Home |
|-----------|------|-----|------|
| Backend | `appuser` | 1000 | `/home/appuser` |
| Frontend (nginx) | `nginx` | 101 | `/var/cache/nginx` |
| Postgres | `postgres` | 999 | `/var/lib/postgresql` |

#### Read-Only Mounts
- **ML models**: `./ml:/app/ml:ro` (backend)
- **Nginx config**: `./nginx.conf:/etc/nginx/conf.d/default.conf:ro` (frontend)

#### Minimal Base Images
- Backend: `python:3.11-slim` (Debian-based, ~120MB)
- Frontend builder: `node:22-alpine` (~180MB)
- Frontend production: `nginx:alpine` (~25MB)
- Database: `postgres:16-alpine` (~150MB)

#### Capabilities
- No additional capabilities granted
- Default Docker seccomp profile applied
- No privileged mode

#### Health Checks
- Backend: HTTP `GET /api/v1/health` (30s interval, 10s timeout)
- Frontend: `wget --spider http://127.0.0.1/` (30s interval, 10s timeout)
- Database: `pg_isready` (10s interval, 5s timeout)

### Network Security

#### Docker Network
- **Network**: `phishguard-network` (bridge, internal)
- **Exposed ports**: 
  - `80` → frontend (nginx)
  - `8000` → backend (FastAPI)
  - `5432` → postgres (optional, for debugging)
- **No direct DB access** from outside compose network

#### TLS/SSL (Production)
- **Termination**: Nginx (frontend container) or external load balancer
- **Certificates**: Mount as secrets, not in image
- **HSTS**: Recommended via nginx config
- **Backend**: HTTP only (trusted internal network)

---

## Known Limitations

### Model Limitations

#### 1. No Labeled Data for Screenshot/Credential Modalities
- **Status**: Rule-based only (heuristics)
- **Impact**: No quantitative performance metrics (PR-AUC, recall, F1)
- **Evidence**: Limited to pattern matches (brand logos, login forms, password fields)
- **False positives**: Legitimate login pages may trigger `suspicious`
- **False negatives**: Novel phishing pages without known patterns
- **Mitigation**: Collect labeled screenshots; train CNN/ViT model

#### 2. Synthetic Fusion Evaluation
- **Method**: URLs and emails paired by label from unrelated datasets
- **Assumption**: Modalities conditionally independent given label
- **Bias**: Favors fusion (modalities never genuinely disagree)
- **Real-world gap**: Actual phishing often uses only one modality
- **Not evaluated**: Stacked LR (experiment only, not served)

#### 3. English-Centric Models
- **Training data**: Primarily English URLs and emails
- **Brand list**: Western services (PayPal, Microsoft, Google, banks)
- **TLD categories**: Biased toward common gTLDs
- **Impact**: Reduced accuracy on non-English phishing
- **Mitigation**: Multilingual training data, Unicode-aware features

#### 4. Static Models (No Online Learning)
- **Retraining**: Manual process (quarterly recommended)
- **Concept drift**: Phishing tactics evolve rapidly
- **Zero-day**: New TLDs, brands, techniques not detected until retrain
- **Mitigation**: Automated retraining pipeline, threat feed integration

#### 5. No External Intelligence at Inference
- **DNS/WHOIS**: Not queried (latency, privacy, rate limits)
- **Reputation APIs**: Not integrated (VirusTotal, Google Safe Browsing, etc.)
- **Certificate validation**: Not performed
- **URL expansion**: Shortened URLs (bit.ly, t.co) not resolved

#### 6. Limited Email Analysis
- **Headers**: Only Subject, From parsed; no SPF/DKIM/DMARC verification
- **Attachments**: Content not analyzed (only filename mentions in body)
- **Threading**: Single email only; no conversation context
- **Rendering**: No JavaScript execution; obfuscated HTML not deobfuscated

#### 7. URL Analysis Constraints
- **Redirects**: Not followed (analyzes only input URL)
- **Dynamic content**: No browser rendering
- **JavaScript**: Not executed
- **CAPTCHA/Challenge pages**: Not handled

### Operational Limitations

#### 1. Single-Instance Architecture
- **Backend**: One uvicorn worker (configurable but not load-balanced)
- **Database**: Single PostgreSQL (no read replicas)
- **Models**: Loaded in each backend process memory
- **Scaling**: Vertical only; horizontal requires Redis for rate limiting, shared storage for models

#### 2. No Authentication/Authorization (Default)
- **API key**: Optional, not required
- **Multi-tenancy**: Not supported
- **RBAC**: Not implemented
- **Audit logging**: Basic request logs only

#### 3. Limited Observability
- **Metrics**: No Prometheus `/metrics` endpoint
- **Tracing**: No distributed tracing (OpenTelemetry)
- **Alerting**: No built-in alerts
- **Dashboard**: No Grafana/dashboards provided

#### 4. Data Retention
- **History**: No automatic cleanup/archival
- **Feedback**: Stored indefinitely
- **GDPR/Compliance**: No deletion API for user data (only analysis delete)

#### 5. Development Defaults
- **SQLite**: Used in dev (not production-grade)
- **Rate limiting**: In-memory (not shared across replicas)
- **Secrets**: `.env` file (not secret manager)
- **CORS**: Permissive localhost defaults

### Security Limitations

#### 1. Model Extraction Risk
- **Exposure**: Probability scores returned for all modalities
- **Attack**: Query API to reconstruct decision boundaries
- **Mitigation**: Rate limiting, no batch endpoints, consider score quantization

#### 2. Adversarial Robustness
- **Not evaluated**: Against evasion attacks (homographs, zero-width chars, encoding)
- **Typosquatting**: Rule-based detection only (character substitution map)
- **HTML obfuscation**: Basic parsing only (BeautifulSoup)

#### 3. Denial of Service
- **Model inference**: CPU-bound, no request queuing/timeout per modality
- **Large uploads**: 1MB limit but no streaming validation
- **Rate limiting**: In-memory (single instance only)

#### 4. Supply Chain
- **Dependencies**: Not pinned to specific hashes (requirements.txt versions only)
- **Base images**: Not scanned for CVEs in CI
- **ML models**: Joblib format (pickle-based, code execution risk if tampered)

---

## Recommended Production Hardening

### Immediate (Before Production)
1. **Enable API key**: Set `PHISHGUARD_API_KEY` with strong random value
2. **Configure CORS**: Restrict `PHISHGUARD_CORS_ORIGINS` to exact production domains
3. **Set rate limits**: Tune `PHISHGUARD_RATE_LIMIT_ANALYZE` for expected traffic
4. **Use PostgreSQL**: Not SQLite; enable SSL (`postgresql+psycopg://...?sslmode=require`)
5. **TLS termination**: Nginx with valid certificates (Let's Encrypt or managed)
6. **Secrets management**: Use Docker secrets / Kubernetes secrets / HashiCorp Vault
7. **Database backups**: Automated daily backups with point-in-time recovery

### Short-Term (First Month)
1. **Redis for rate limiting**: Shared across backend replicas
2. **Prometheus metrics**: Add `/metrics` endpoint with key counters/histograms
3. **Structured logging**: Ship to ELK/Loki/Datadog
4. **Health check enhancement**: Deep checks (DB, model loaded, disk space)
5. **CVE scanning**: Add Trivy/Snyk to CI pipeline for base images
6. **Dependency pinning**: `pip compile --generate-hashes` for reproducible builds

### Medium-Term (Quarter)
1. **Horizontal scaling**: Multiple backend replicas behind load balancer
2. **Model versioning**: A/B testing, canary deployment for model updates
3. **Threat intel integration**: URL reputation API (optional, async)
4. **Feedback loop**: Automated retraining pipeline from user feedback
5. **Advanced fusion**: Deploy stacked LR / neural fusion with monitoring
6. **Multi-tenancy**: Organization isolation, API keys per tenant

### Long-Term (Ongoing)
1. **Screenshot/Credential models**: Collect labeled data, train CNN/Transformer
2. **Adversarial training**: Robustness evaluation, adversarial examples in training
3. **Real-time streaming**: Kafka/Pulsar for high-volume analysis pipeline
4. **Explainability**: SHAP/LIME for model decisions, evidence visualization
5. **Compliance**: SOC2, GDPR data deletion, audit logging

---

## Threat Model Summary

| Asset | Threat | Likelihood | Impact | Current Mitigation | Recommended |
|-------|--------|------------|--------|-------------------|-------------|
| Model IP | Extraction via API | Medium | High | Rate limiting | Score quantization, watermarking |
| User data | PII in logs | Low | High | Redaction patterns | Automated log scanning |
| User data | DB breach | Low | High | Non-root, network isolation | Encryption at rest, TDE |
| Availability | DoS via inference | Medium | Medium | Rate limits, body limits | Redis rate limit, request queue |
| Availability | Container escape | Low | Critical | Non-root, minimal images | gVisor/Kata, seccomp |
| Integrity | Model tampering | Low | High | Read-only mount | Signed artifacts, verification |
| Integrity | Supply chain | Low | Critical | - | SBOM, signed deps, CVE scan |

---

## Compliance Notes

- **GDPR**: Personal data (email content) processed in-memory; history stores only sanitized URL host. No automated deletion - implement `/analyses/{id}` DELETE for right to erasure.
- **SOC 2**: No audit logging, no access controls, no encryption at rest. Not compliant without additions.
- **PCI DSS**: Not applicable (no payment processing). If extended, would need segmentation, encryption, audit trails.
- **HIPAA**: Not applicable. No PHI processed.

---

## Incident Response

### Suspected Model Extraction
1. Check rate limit logs for unusual patterns
2. Rotate API key if enabled
3. Consider temporary rate limit reduction
4. Monitor prediction distribution for anomalies

### Data Breach
1. Isolate affected containers (`docker compose down`)
2. Rotate all secrets (DB password, API key)
3. Assess log exposure (redaction effectiveness)
4. Notify stakeholders per legal requirements

### Model Degradation
1. Check evaluation endpoint for metric drops
2. Compare prediction distributions to baseline
3. Trigger retraining pipeline
4. Rollback to previous model version if available

---

## Security Contacts

- **Security issues**: Report via GitHub Security Advisories (private)
- **Maintainer**: [Project maintainer contact]
- **Response time**: Best effort (open source project)

---

*Last updated: 2026-12-02*
*Version: 1.0.0*