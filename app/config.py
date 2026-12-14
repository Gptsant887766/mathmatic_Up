"""Environment-based configuration. No secrets are hard-coded here."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache


def _normalise_db_url(url: str) -> str:
    """Render gives `postgres://` or `postgresql://`; SQLAlchemy + psycopg3 wants `postgresql+psycopg://`."""
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


def _bool(value: str | None, default: bool) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    database_url: str
    mcp_api_key: str | None
    teacher_password: str | None
    public_base_url: str
    timezone: str = "Asia/Kolkata"
    log_level: str = "INFO"
    db_pool_size: int = 5
    db_max_overflow: int = 5
    oauth_enabled: bool = True
    access_token_ttl_seconds: int = 60 * 60 * 24  # 1 day
    refresh_token_ttl_seconds: int = 60 * 60 * 24 * 90  # 90 days
    allowed_hosts: list[str] = field(default_factory=list)

    @property
    def mcp_url(self) -> str:
        return self.public_base_url.rstrip("/") + "/mcp"


def load_settings() -> Settings:
    db = os.environ.get("DATABASE_URL", "").strip()
    if not db:
        raise RuntimeError("DATABASE_URL is not set. See .env.example.")
    base = (
        os.environ.get("PUBLIC_BASE_URL", "").strip()
        or os.environ.get("RENDER_EXTERNAL_URL", "").strip()  # set automatically by Render
        or f"http://localhost:{os.environ.get('PORT', '8000')}"
    )
    api_key = os.environ.get("MCP_API_KEY", "").strip() or None
    password = os.environ.get("TEACHER_PASSWORD", "").strip() or None
    if api_key is not None and len(api_key) < 24:
        raise RuntimeError("MCP_API_KEY must be at least 24 characters (use a long random value).")
    if password is not None and len(password) < 10:
        raise RuntimeError("TEACHER_PASSWORD must be at least 10 characters.")
    if api_key is None and password is None:
        raise RuntimeError(
            "Set MCP_API_KEY and/or TEACHER_PASSWORD. The server refuses to start without authentication."
        )
    hosts = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()]
    return Settings(
        database_url=_normalise_db_url(db),
        mcp_api_key=api_key,
        teacher_password=password,
        public_base_url=base.rstrip("/"),
        timezone=os.environ.get("APP_TIMEZONE", "Asia/Kolkata"),
        log_level=os.environ.get("LOG_LEVEL", "INFO").upper(),
        db_pool_size=int(os.environ.get("DB_POOL_SIZE", "5")),
        db_max_overflow=int(os.environ.get("DB_MAX_OVERFLOW", "5")),
        oauth_enabled=_bool(os.environ.get("OAUTH_ENABLED"), True) and password is not None,
        allowed_hosts=hosts,
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return load_settings()
