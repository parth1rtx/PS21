import logging
import re


# Patterns to redact from log output
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
URL_WITH_QUERY_RE = re.compile(r"\bhttps?://[^\s]*\?[^\s]*\b")
BEARER_TOKEN_RE = re.compile(r"Bearer\s+[A-Za-z0-9._-]+", re.IGNORECASE)
API_KEY_RE = re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*[A-Za-z0-9._-]+")
POTENTIAL_SECRET_RE = re.compile(r"\b[A-Za-z0-9]{32,}\b")  # long hex/base64 strings


REDACTION_PATTERNS = [
    (EMAIL_RE, "[email]"),
    (URL_WITH_QUERY_RE, "[url_with_query]"),
    (BEARER_TOKEN_RE, "Bearer [redacted]"),
    (API_KEY_RE, r"\1=[redacted]"),
    (POTENTIAL_SECRET_RE, "[secret]"),
]


class RedactingFilter(logging.Filter):
    """Remove sensitive data from log records before they are emitted."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._redact(record.msg)
        if record.args:
            record.args = tuple(
                self._redact(arg) if isinstance(arg, str) else arg for arg in record.args
            )
        return True

    def _redact(self, text: str) -> str:
        for pattern, replacement in REDACTION_PATTERNS:
            text = pattern.sub(replacement, text)
        return text