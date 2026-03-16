"""
API Key authentication: require X-API-KEY header matching master key from .env.
"""
import os
from fastapi import Header, HTTPException

API_KEY_HEADER = "X-API-KEY"


def get_master_key() -> str:
    key = os.environ.get("API_MASTER_KEY", "").strip()
    if not key:
        raise RuntimeError("API_MASTER_KEY must be set in environment (.env)")
    return key


def is_auth_configured() -> bool:
    """Return True if API_MASTER_KEY is set (for health check)."""
    return bool(os.environ.get("API_MASTER_KEY", "").strip())


async def verify_api_key(x_api_key: str = Header(..., alias=API_KEY_HEADER)) -> None:
    """Dependency: raises 401 if X-API-KEY is missing or invalid."""
    try:
        master = get_master_key()
    except RuntimeError:
        raise HTTPException(
            status_code=503,
            detail="Server misconfigured: API_MASTER_KEY not set in environment",
        )
    if not x_api_key or x_api_key != master:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")
