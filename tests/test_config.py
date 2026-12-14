import pytest

from app.config import _normalise_db_url, load_settings


def test_render_database_url_is_normalised():
    assert _normalise_db_url("postgres://u:p@h/db") == "postgresql+psycopg://u:p@h/db"
    assert _normalise_db_url("postgresql://u:p@h/db") == "postgresql+psycopg://u:p@h/db"


def test_server_refuses_to_start_without_auth(monkeypatch):
    monkeypatch.delenv("MCP_API_KEY", raising=False)
    monkeypatch.delenv("TEACHER_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match="authentication"):
        load_settings()


def test_short_api_key_rejected(monkeypatch):
    monkeypatch.setenv("MCP_API_KEY", "short")
    with pytest.raises(RuntimeError, match="24"):
        load_settings()


def test_render_external_url_used_when_public_url_missing(monkeypatch):
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)
    monkeypatch.setenv("RENDER_EXTERNAL_URL", "https://uptgt-ai-teacher.onrender.com")
    s = load_settings()
    assert s.mcp_url == "https://uptgt-ai-teacher.onrender.com/mcp"


def test_oauth_disabled_without_password(monkeypatch):
    monkeypatch.delenv("TEACHER_PASSWORD", raising=False)
    assert load_settings().oauth_enabled is False
