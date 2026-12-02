import hmac
import os
from typing import Annotated

from fastapi import Header, HTTPException


def require_api_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    """If PHISHGUARD_API_KEY is set, history endpoints require it in the X-API-Key header."""
    expected = os.environ.get("PHISHGUARD_API_KEY")
    if not expected:
        return
    if not x_api_key or not hmac.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="Missing or invalid API key")