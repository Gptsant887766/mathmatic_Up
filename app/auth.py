"""Authentication.

Two ways in, both sent as `Authorization: Bearer <token>`:

1. Static API key (`MCP_API_KEY`). For Claude Code, the MCP Inspector, `mcp-remote`, and Claude
   organisations whose Owner can add "request headers" to a custom connector (beta).
2. OAuth 2.1 (authorization code + PKCE S256, dynamic client registration). This is what the
   Claude apps (web, desktop, mobile) use for custom connectors by default. It is a single-user
   authorization server: the consent page asks for `TEACHER_PASSWORD`.

Only SHA-256 hashes of issued tokens are stored in the database.
"""

from __future__ import annotations

import hashlib
import hmac
import html
import logging
import secrets
import time
import anyio
from mcp.server.auth.provider import (
    AccessToken,
    AuthorizationCode,
    AuthorizationParams,
    RefreshToken,
    construct_redirect_uri,
)
from mcp.shared.auth import OAuthClientInformationFull, OAuthToken
from sqlalchemy import delete, select
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response

from app.config import Settings
from app.db import session_scope
from app.models import OAuthClient, OAuthCode, OAuthPending, OAuthToken as TokenRow

log = logging.getLogger("uptgt.auth")

SCOPE = "teacher"
STATIC_CLIENT_ID = "static-api-key"
CODE_TTL = 300
PENDING_TTL = 600
MAX_LOGIN_ATTEMPTS = 5


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _constant_eq(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    return hmac.compare_digest(a.encode(), b.encode())


class TeacherOAuthProvider:
    """Implements mcp.server.auth.provider.OAuthAuthorizationServerProvider backed by PostgreSQL."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._failed: dict[str, int] = {}

    # ---- static key + token verification
    async def load_access_token(self, token: str) -> AccessToken | None:
        if _constant_eq(token, self.settings.mcp_api_key):
            return AccessToken(token=token, client_id=STATIC_CLIENT_ID, scopes=[SCOPE], expires_at=None)
        if not self.settings.oauth_enabled:
            return None

        def q() -> AccessToken | None:
            with session_scope() as s:
                row = s.get(TokenRow, _hash(token))
                if row is None or row.kind != "access" or row.revoked:
                    return None
                if row.expires_at is not None and row.expires_at < time.time():
                    return None
                return AccessToken(token=token, client_id=row.client_id, scopes=list(row.scopes), expires_at=row.expires_at, resource=row.resource)

        return await anyio.to_thread.run_sync(q)

    # ---- clients (DCR)
    async def get_client(self, client_id: str) -> OAuthClientInformationFull | None:
        def q():
            with session_scope() as s:
                row = s.get(OAuthClient, client_id)
                return OAuthClientInformationFull.model_validate(row.client_info) if row else None

        return await anyio.to_thread.run_sync(q)

    async def register_client(self, client_info: OAuthClientInformationFull) -> None:
        data = client_info.model_dump(mode="json", exclude_none=True)

        def q():
            with session_scope() as s:
                s.merge(OAuthClient(client_id=client_info.client_id, client_info=data))

        await anyio.to_thread.run_sync(q)
        log.info("Registered OAuth client %s (%s)", client_info.client_id, client_info.client_name)

    # ---- authorize -> our password page
    async def authorize(self, client: OAuthClientInformationFull, params: AuthorizationParams) -> str:
        txn = secrets.token_urlsafe(24)
        data = params.model_dump(mode="json")

        def q():
            with session_scope() as s:
                s.execute(delete(OAuthPending).where(OAuthPending.expires_at < time.time()))
                s.add(OAuthPending(txn=txn, client_id=client.client_id, params=data, expires_at=time.time() + PENDING_TTL))

        await anyio.to_thread.run_sync(q)
        return f"{self.settings.public_base_url}/oauth/login?txn={txn}"

    async def load_authorization_code(self, client: OAuthClientInformationFull, authorization_code: str) -> AuthorizationCode | None:
        def q():
            with session_scope() as s:
                row = s.get(OAuthCode, authorization_code)
                if row is None or row.client_id != client.client_id or row.expires_at < time.time():
                    return None
                return AuthorizationCode.model_validate(row.data)

        return await anyio.to_thread.run_sync(q)

    def _issue(self, s, client_id: str, scopes: list[str], resource: str | None) -> OAuthToken:
        access, refresh = secrets.token_urlsafe(40), secrets.token_urlsafe(48)
        now = int(time.time())
        s.add(TokenRow(token_hash=_hash(access), kind="access", client_id=client_id, scopes=scopes, resource=resource,
                       expires_at=now + self.settings.access_token_ttl_seconds))
        s.add(TokenRow(token_hash=_hash(refresh), kind="refresh", client_id=client_id, scopes=scopes, resource=resource,
                       expires_at=now + self.settings.refresh_token_ttl_seconds))
        return OAuthToken(access_token=access, token_type="Bearer", expires_in=self.settings.access_token_ttl_seconds,
                          scope=" ".join(scopes), refresh_token=refresh)

    async def exchange_authorization_code(self, client: OAuthClientInformationFull, authorization_code: AuthorizationCode) -> OAuthToken:
        def q():
            with session_scope() as s:
                row = s.get(OAuthCode, authorization_code.code)
                if row is None:
                    from mcp.server.auth.provider import TokenError

                    raise TokenError("invalid_grant", "authorization code already used")
                s.delete(row)  # single use
                return self._issue(s, client.client_id, authorization_code.scopes or [SCOPE], authorization_code.resource)

        return await anyio.to_thread.run_sync(q)

    async def load_refresh_token(self, client: OAuthClientInformationFull, refresh_token: str) -> RefreshToken | None:
        def q():
            with session_scope() as s:
                row = s.get(TokenRow, _hash(refresh_token))
                if row is None or row.kind != "refresh" or row.revoked or row.client_id != client.client_id:
                    return None
                if row.expires_at is not None and row.expires_at < time.time():
                    return None
                return RefreshToken(token=refresh_token, client_id=row.client_id, scopes=list(row.scopes), expires_at=row.expires_at, resource=row.resource)

        return await anyio.to_thread.run_sync(q)

    async def exchange_refresh_token(self, client: OAuthClientInformationFull, refresh_token: RefreshToken, scopes: list[str]) -> OAuthToken:
        def q():
            with session_scope() as s:
                old = s.get(TokenRow, _hash(refresh_token.token))
                if old is not None:
                    old.revoked = True  # rotate refresh tokens (OAuth 2.1 public clients)
                return self._issue(s, client.client_id, scopes or refresh_token.scopes, refresh_token.resource)

        return await anyio.to_thread.run_sync(q)

    async def revoke_token(self, token: AccessToken | RefreshToken) -> None:
        def q():
            with session_scope() as s:
                row = s.get(TokenRow, _hash(token.token))
                if row is not None:
                    row.revoked = True

        await anyio.to_thread.run_sync(q)

    # ---- password page
    async def login_page(self, request: Request) -> Response:
        txn = request.query_params.get("txn") or ""
        if request.method == "GET":
            return HTMLResponse(_login_html(txn, ""), headers=_NO_CACHE)
        form = await request.form()
        txn = str(form.get("txn", ""))
        password = str(form.get("password", ""))

        def load():
            with session_scope() as s:
                row = s.get(OAuthPending, txn)
                if row is None or row.expires_at < time.time():
                    return None
                return row.client_id, dict(row.params)

        pending = await anyio.to_thread.run_sync(load)
        if pending is None:
            return HTMLResponse(_message_html("Ye login link expire ho gaya. Claude mein dobara Connect dabao."), status_code=400, headers=_NO_CACHE)
        if not _constant_eq(password, self.settings.teacher_password):
            self._failed[txn] = self._failed.get(txn, 0) + 1
            log.warning("Failed teacher login attempt (%s) for txn", self._failed[txn])
            await anyio.sleep(1.0)
            if self._failed[txn] >= MAX_LOGIN_ATTEMPTS:
                await anyio.to_thread.run_sync(lambda: _drop_pending(txn))
                return HTMLResponse(_message_html("Bahut galat attempts. Claude mein dobara Connect dabao."), status_code=403, headers=_NO_CACHE)
            return HTMLResponse(_login_html(txn, "Password galat hai. Dobara try karo."), status_code=401, headers=_NO_CACHE)
        client_id, params = pending
        code = secrets.token_urlsafe(32)
        auth_code = AuthorizationCode(
            code=code, scopes=params.get("scopes") or [SCOPE], expires_at=time.time() + CODE_TTL, client_id=client_id,
            code_challenge=params["code_challenge"], redirect_uri=params["redirect_uri"],
            redirect_uri_provided_explicitly=params["redirect_uri_provided_explicitly"], resource=params.get("resource"), subject="student",
        )

        def save():
            with session_scope() as s:
                s.execute(delete(OAuthPending).where(OAuthPending.txn == txn))
                s.execute(delete(OAuthCode).where(OAuthCode.expires_at < time.time()))
                s.add(OAuthCode(code=code, client_id=client_id, data=auth_code.model_dump(mode="json"), expires_at=auth_code.expires_at))

        await anyio.to_thread.run_sync(save)
        self._failed.pop(txn, None)
        log.info("Teacher login succeeded; issuing authorization code for client %s", client_id)
        return RedirectResponse(construct_redirect_uri(params["redirect_uri"], code=code, state=params.get("state")), status_code=302)


def _drop_pending(txn: str) -> None:
    with session_scope() as s:
        s.execute(delete(OAuthPending).where(OAuthPending.txn == txn))


_NO_CACHE = {"Cache-Control": "no-store", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer"}

_STYLE = """body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f6f7f9;margin:0;display:flex;min-height:100vh;
align-items:center;justify-content:center}main{background:#fff;padding:28px;border-radius:12px;max-width:380px;width:90%;
box-shadow:0 2px 12px rgba(0,0,0,.08)}h1{font-size:20px;margin:0 0 6px}p{color:#444;font-size:14px}input{width:100%;padding:10px;
font-size:16px;margin:10px 0;box-sizing:border-box;border:1px solid #ccc;border-radius:8px}button{width:100%;padding:11px;font-size:16px;
border:0;border-radius:8px;background:#1f6feb;color:#fff;cursor:pointer}.err{color:#b42318}"""


def _login_html(txn: str, error: str) -> str:
    err = f'<p class="err">{html.escape(error)}</p>' if error else ""
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UPTGT AI Teacher - Connect</title><style>{_STYLE}</style></head><body><main><h1>UPTGT AI Teacher</h1>
<p>Claude aapke progress ko padhne aur save karne ki permission maang raha hai. Apna teacher password daalo.</p>{err}
<form method="post" action="/oauth/login"><input type="hidden" name="txn" value="{html.escape(txn)}">
<input type="password" name="password" placeholder="Teacher password" autocomplete="current-password" required autofocus>
<button type="submit">Allow Claude</button></form></main></body></html>"""


def _message_html(msg: str) -> str:
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>UPTGT AI Teacher</title><style>{_STYLE}</style></head><body><main><h1>UPTGT AI Teacher</h1><p>{html.escape(msg)}</p></main></body></html>"""


class StaticKeyVerifier:
    """Token verifier used when OAuth is disabled (no TEACHER_PASSWORD)."""

    def __init__(self, settings: Settings):
        self.settings = settings

    async def verify_token(self, token: str) -> AccessToken | None:
        if _constant_eq(token, self.settings.mcp_api_key):
            return AccessToken(token=token, client_id=STATIC_CLIENT_ID, scopes=[SCOPE], expires_at=None)
        return None
