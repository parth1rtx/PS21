import os
import sys
from typing import list

REQUIRED_VARS = [
    "PHISHGUARD_DATABASE_URL",
    "PHISHGUARD_URL_MODEL_DIR",
    "PHISHGUARD_EMAIL_MODEL_DIR",
]

OPTIONAL_VARS = [
    "PHISHGUARD_CORS_ORIGINS",
    "PHISHGUARD_RATE_LIMIT_ANALYZE",
    "PHISHGUARD_RATE_LIMIT_OTHER",
    "PHISHGUARD_API_KEY",
]


def validate_env() -> list[str]:
    """Validate required environment variables. Returns list of errors."""
    errors: list[str] = []

    for var in REQUIRED_VARS:
        value = os.environ.get(var)
        if not value or not value.strip():
            errors.append(f"Missing required environment variable: {var}")

    # Validate rate limits are integers
    for var in ["PHISHGUARD_RATE_LIMIT_ANALYZE", "PHISHGUARD_RATE_LIMIT_OTHER"]:
        value = os.environ.get(var)
        if value:
            try:
                int(value)
            except ValueError:
                errors.append(f"Invalid integer for {var}: {value}")

    # Validate model directories exist AND contain model artifacts
    url_dir = os.environ.get("PHISHGUARD_URL_MODEL_DIR")
    email_dir = os.environ.get("PHISHGUARD_EMAIL_MODEL_DIR")
    if url_dir:
        if not os.path.isdir(url_dir):
            errors.append(f"URL model directory does not exist: {url_dir}")
        elif not any(f.endswith((".joblib", ".pkl", ".lgb")) for f in os.listdir(url_dir)):
            errors.append(f"URL model directory has no model artifacts (.joblib/.pkl/.lgb): {url_dir}")
    if email_dir:
        if not os.path.isdir(email_dir):
            errors.append(f"Email model directory does not exist: {email_dir}")
        elif not any(f.endswith((".joblib", ".pkl", ".lgb")) for f in os.listdir(email_dir)):
            errors.append(f"Email model directory has no model artifacts (.joblib/.pkl/.lgb): {email_dir}")

    # Validate database connectivity
    db_url = os.environ.get("PHISHGUARD_DATABASE_URL")
    if db_url:
        try:
            from sqlalchemy import create_engine, text
            from sqlalchemy.exc import DatabaseError, OperationalError

            engine = create_engine(db_url, pool_pre_ping=True)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            engine.dispose()
        except (OperationalError, DatabaseError) as e:
            errors.append(f"Database connection failed: {e}")

    return errors


def check_env() -> None:
    """Validate environment and exit if invalid."""
    errors = validate_env()
    if errors:
        print("Environment validation failed:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)


def get_database_url() -> str:
    """Get validated database URL."""
    url = os.environ.get("PHISHGUARD_DATABASE_URL")
    if not url:
        raise ValueError("PHISHGUARD_DATABASE_URL is required")
    return url


def get_cors_origins() -> list[str]:
    """Get CORS origins list."""
    origins = os.environ.get("PHISHGUARD_CORS_ORIGINS", "")
    if not origins:
        return []
    return [o.strip() for o in origins.split(",") if o.strip()]


def get_rate_limits() -> tuple[int, int]:
    """Get validated rate limits."""
    analyze = int(os.environ.get("PHISHGUARD_RATE_LIMIT_ANALYZE", "20"))
    other = int(os.environ.get("PHISHGUARD_RATE_LIMIT_OTHER", "120"))
    return analyze, other


def get_model_dirs() -> dict:
    """Get model directory paths."""
    return {
        "url": os.environ.get("PHISHGUARD_URL_MODEL_DIR", "/app/ml/artifacts/url"),
        "email": os.environ.get("PHISHGUARD_EMAIL_MODEL_DIR", "/app/ml/artifacts/email"),
    }
