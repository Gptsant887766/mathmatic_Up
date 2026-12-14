"""Health endpoint, bearer authentication and the OAuth 2.1 flow used by Claude custom connectors."""

from __future__ import annotations

from urllib.parse import parse_qs, urlparse

import httpx2
import pytest

from tests.conftest import API_KEY, PASSWORD
from tests.helpers import mcp_client, pkce_pair

INIT = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "pytest", "version": "1"}}}
HDRS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}


def test_health_endpoint_reports_database(live_server):
    r = httpx2.get(f"{live_server}/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok" and body["database"] == "ok" and body["service"] == "UPTGT_AI_TEACHER"


def test_health_and_root_need_no_auth_and_leak_no_data(live_server):
    r = httpx2.get(f"{live_server}/")
    assert r.status_code == 200
    assert "Santosh" not in r.text


def test_mcp_requires_bearer_token(live_server):
    r = httpx2.post(f"{live_server}/mcp", json=INIT, headers=HDRS)
    assert r.status_code == 401
    assert "resource_metadata=" in r.headers["www-authenticate"]


def test_mcp_rejects_wrong_token(live_server):
    r = httpx2.post(f"{live_server}/mcp", json=INIT, headers={**HDRS, "Authorization": "Bearer wrong-token-value"})
    assert r.status_code == 401


def test_token_in_query_string_is_not_accepted(live_server):
    r = httpx2.post(f"{live_server}/mcp?token={API_KEY}", json=INIT, headers=HDRS)
    assert r.status_code == 401


def test_mcp_accepts_static_api_key(live_server):
    r = httpx2.post(f"{live_server}/mcp", json=INIT, headers={**HDRS, "Authorization": f"Bearer {API_KEY}"})
    assert r.status_code == 200
    assert r.json()["result"]["serverInfo"]["name"] == "UPTGT_AI_TEACHER"


def test_discovery_metadata(live_server):
    prm = httpx2.get(f"{live_server}/.well-known/oauth-protected-resource/mcp").json()
    assert prm["resource"] == f"{live_server}/mcp"
    assert prm["authorization_servers"][0].rstrip("/") == live_server
    asm = httpx2.get(f"{live_server}/.well-known/oauth-authorization-server").json()
    assert asm["code_challenge_methods_supported"] == ["S256"]
    assert asm["registration_endpoint"].endswith("/register")


def _register(base: str) -> dict:
    r = httpx2.post(f"{base}/register", json={
        "redirect_uris": ["https://claude.ai/api/mcp/auth_callback"], "client_name": "Claude",
        "token_endpoint_auth_method": "none", "grant_types": ["authorization_code", "refresh_token"], "response_types": ["code"]})
    assert r.status_code == 201, r.text
    return r.json()


def _authorize(base: str, client_id: str, challenge: str) -> str:
    r = httpx2.get(f"{base}/authorize", params={
        "response_type": "code", "client_id": client_id, "redirect_uri": "https://claude.ai/api/mcp/auth_callback",
        "code_challenge": challenge, "code_challenge_method": "S256", "state": "xyz", "scope": "teacher", "resource": f"{base}/mcp"},
        follow_redirects=False)
    assert r.status_code == 302, r.text
    loc = r.headers["location"]
    assert "/oauth/login?txn=" in loc
    return parse_qs(urlparse(loc).query)["txn"][0]


@pytest.mark.anyio
async def test_full_oauth_flow_dcr_pkce_password_refresh(live_server):
    base = live_server
    client = _register(base)
    verifier, challenge = pkce_pair()
    txn = _authorize(base, client["client_id"], challenge)

    page = httpx2.get(f"{base}/oauth/login", params={"txn": txn})
    assert page.status_code == 200 and "password" in page.text.lower()

    bad = httpx2.post(f"{base}/oauth/login", data={"txn": txn, "password": "not-the-password"}, follow_redirects=False)
    assert bad.status_code == 401

    ok = httpx2.post(f"{base}/oauth/login", data={"txn": txn, "password": PASSWORD}, follow_redirects=False)
    assert ok.status_code == 302
    q = parse_qs(urlparse(ok.headers["location"]).query)
    assert ok.headers["location"].startswith("https://claude.ai/api/mcp/auth_callback")
    assert q["state"] == ["xyz"]
    code = q["code"][0]

    wrong_verifier = httpx2.post(f"{base}/token", data={
        "grant_type": "authorization_code", "code": code, "redirect_uri": "https://claude.ai/api/mcp/auth_callback",
        "client_id": client["client_id"], "code_verifier": "x" * 50})
    assert wrong_verifier.status_code == 400

    tok = httpx2.post(f"{base}/token", data={
        "grant_type": "authorization_code", "code": code, "redirect_uri": "https://claude.ai/api/mcp/auth_callback",
        "client_id": client["client_id"], "code_verifier": verifier})
    assert tok.status_code == 200, tok.text
    tokens = tok.json()
    assert tokens["token_type"] == "Bearer" and tokens["refresh_token"]

    reuse = httpx2.post(f"{base}/token", data={
        "grant_type": "authorization_code", "code": code, "redirect_uri": "https://claude.ai/api/mcp/auth_callback",
        "client_id": client["client_id"], "code_verifier": verifier})
    assert reuse.status_code == 400  # codes are single-use

    async with mcp_client(base, tokens["access_token"]) as c:
        res = await c.call_tool("get_student_profile", {})
        assert not res.is_error and res.structured_content["name"] == "Santosh"

    ref = httpx2.post(f"{base}/token", data={"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"], "client_id": client["client_id"]})
    assert ref.status_code == 200, ref.text
    new = ref.json()
    assert new["access_token"] != tokens["access_token"]
    again = httpx2.post(f"{base}/token", data={"grant_type": "refresh_token", "refresh_token": tokens["refresh_token"], "client_id": client["client_id"]})
    assert again.status_code == 400  # refresh tokens rotate


def test_login_locks_after_repeated_wrong_passwords(live_server):
    client = _register(live_server)
    _, challenge = pkce_pair()
    txn = _authorize(live_server, client["client_id"], challenge)
    codes = [httpx2.post(f"{live_server}/oauth/login", data={"txn": txn, "password": "nope-nope"}, follow_redirects=False).status_code
             for _ in range(5)]
    assert codes[-1] == 403
    late = httpx2.post(f"{live_server}/oauth/login", data={"txn": txn, "password": PASSWORD}, follow_redirects=False)
    assert late.status_code == 400


def test_tokens_are_stored_hashed(live_server, db):
    from sqlalchemy import select

    from app.models import OAuthToken

    client = _register(live_server)
    verifier, challenge = pkce_pair()
    txn = _authorize(live_server, client["client_id"], challenge)
    ok = httpx2.post(f"{live_server}/oauth/login", data={"txn": txn, "password": PASSWORD}, follow_redirects=False)
    code = parse_qs(urlparse(ok.headers["location"]).query)["code"][0]
    tokens = httpx2.post(f"{live_server}/token", data={"grant_type": "authorization_code", "code": code, "client_id": client["client_id"],
                                                       "redirect_uri": "https://claude.ai/api/mcp/auth_callback", "code_verifier": verifier}).json()
    hashes = set(db.scalars(select(OAuthToken.token_hash)).all())
    assert tokens["access_token"] not in hashes and len(hashes) == 2
