"""Google OIDC and X OAuth 2.0 helpers (PKCE, state, nonce).

Credentials come from the environment. Missing credentials hide that provider.
Secrets are never written to logs. Tests mock ``http_post`` / ``http_get`` and
Google token verification.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import secrets
from urllib.parse import urlencode

import jwt
import requests
from flask import current_app, session, url_for
from jwt import PyJWKClient

log = logging.getLogger("hpl.oauth")

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
GOOGLE_ISSUERS = ("https://accounts.google.com", "accounts.google.com")
GOOGLE_SCOPES = "openid email profile"

X_AUTH_URL = "https://twitter.com/i/oauth2/authorize"
X_TOKEN_URL = "https://api.twitter.com/2/oauth2/token"
X_USER_URL = "https://api.twitter.com/2/users/me"
X_SCOPES = "users.read tweet.read users.email"

PROVIDERS = ("google", "x")
# LinkedIn is reserved as a same-size third slot and is not rendered yet.
RESERVED_PROVIDERS = ("linkedin",)

HTTP_TIMEOUT = 10


def _cfg(name: str, default: str = "") -> str:
    return (current_app.config.get(name) or default or "").strip()


def provider_enabled(provider: str) -> bool:
    if provider == "google":
        return bool(_cfg("GOOGLE_CLIENT_ID") and _cfg("GOOGLE_CLIENT_SECRET"))
    if provider == "x":
        return bool(_cfg("X_CLIENT_ID") and _cfg("X_CLIENT_SECRET"))
    return False


def enabled_providers() -> list[str]:
    return [name for name in PROVIDERS if provider_enabled(name)]


def provider_label(provider: str) -> str:
    return {"google": "Google", "x": "X", "linkedin": "LinkedIn"}.get(provider, provider)


def callback_url(provider: str) -> str:
    return url_for(f"auth.{provider}_callback", _external=True)


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def make_pkce() -> tuple[str, str]:
    verifier = _b64url(secrets.token_bytes(32))
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def begin_oauth(provider: str, next_url: str, surface: str = "auth") -> str:
    """Store state/nonce/PKCE on the session and return the provider authorize URL."""
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier, challenge = make_pkce()
    session["oauth_state"] = state
    session["oauth_nonce"] = nonce
    session["oauth_verifier"] = verifier
    session["oauth_provider"] = provider
    session["oauth_next"] = next_url
    session["oauth_surface"] = surface if surface in ("auth", "inline") else "auth"
    session["oauth_started"] = True

    if current_app.config.get("OAUTH_MOCK") and not current_app.config.get("PRODUCTION"):
        return url_for("auth.mock_authorize", provider=provider, state=state, nonce=nonce)

    if provider == "google":
        params = {
            "client_id": _cfg("GOOGLE_CLIENT_ID"),
            "redirect_uri": callback_url("google"),
            "response_type": "code",
            "scope": GOOGLE_SCOPES,
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "access_type": "online",
            "prompt": "select_account",
        }
        return f"{_cfg('GOOGLE_AUTH_URL', GOOGLE_AUTH_URL)}?{urlencode(params)}"

    params = {
        "response_type": "code",
        "client_id": _cfg("X_CLIENT_ID"),
        "redirect_uri": callback_url("x"),
        "scope": X_SCOPES,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    return f"{_cfg('X_AUTH_URL', X_AUTH_URL)}?{urlencode(params)}"


def pop_oauth_session() -> dict:
    data = {
        "state": session.pop("oauth_state", None),
        "nonce": session.pop("oauth_nonce", None),
        "verifier": session.pop("oauth_verifier", None),
        "provider": session.pop("oauth_provider", None),
        "next": session.pop("oauth_next", None),
        "surface": session.pop("oauth_surface", None) or "auth",
    }
    session.pop("oauth_started", None)
    return data


def http_post(url: str, data: dict, headers: dict | None = None, auth=None):
    return requests.post(url, data=data, headers=headers or {}, auth=auth, timeout=HTTP_TIMEOUT)


def http_get(url: str, headers: dict | None = None, params: dict | None = None):
    return requests.get(url, headers=headers or {}, params=params or {}, timeout=HTTP_TIMEOUT)


def _token_error(provider: str, response) -> None:
    log.warning("OAuth token exchange failed for %s (status %s)", provider, getattr(response, "status_code", "?"))


def exchange_google(code: str, verifier: str) -> dict:
    response = http_post(
        _cfg("GOOGLE_TOKEN_URL", GOOGLE_TOKEN_URL),
        {
            "code": code,
            "client_id": _cfg("GOOGLE_CLIENT_ID"),
            "client_secret": _cfg("GOOGLE_CLIENT_SECRET"),
            "redirect_uri": callback_url("google"),
            "grant_type": "authorization_code",
            "code_verifier": verifier,
        },
        headers={"Accept": "application/json"},
    )
    if response.status_code != 200:
        _token_error("google", response)
        raise ValueError("google_token")
    payload = response.json()
    id_token = payload.get("id_token")
    if not id_token:
        raise ValueError("google_token")
    return payload


def verify_google_id_token(id_token: str, nonce: str) -> dict:
    """Verify signature, audience, issuer, expiry, and nonce. Return claims."""
    jwks_url = _cfg("GOOGLE_JWKS_URL", GOOGLE_JWKS_URL)
    client = PyJWKClient(jwks_url, cache_keys=True)
    signing_key = client.get_signing_key_from_jwt(id_token)
    claims = jwt.decode(
        id_token,
        signing_key.key,
        algorithms=["RS256"],
        audience=_cfg("GOOGLE_CLIENT_ID"),
        options={"require": ["exp", "iat", "sub"]},
    )
    issuer = claims.get("iss")
    if issuer not in GOOGLE_ISSUERS:
        raise ValueError("google_issuer")
    expected = nonce or ""
    got = str(claims.get("nonce") or "")
    if not expected or not got or not hmac.compare_digest(got, expected):
        raise ValueError("google_nonce")
    return claims


def google_profile_from_claims(claims: dict) -> dict:
    email = (claims.get("email") or "").strip().lower() or None
    verified = claims.get("email_verified")
    email_verified = verified is True or str(verified).lower() == "true"
    name = (claims.get("name") or "").strip()
    if not name and email:
        name = email.split("@")[0]
    return {
        "provider": "google",
        "provider_user_id": str(claims.get("sub") or ""),
        "email": email if email_verified else None,
        "email_verified": email_verified,
        "display_name": name[:80] or "Google user",
        "raw_email": email,
    }


def exchange_x(code: str, verifier: str) -> dict:
    client_id = _cfg("X_CLIENT_ID")
    client_secret = _cfg("X_CLIENT_SECRET")
    basic = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("ascii")
    response = http_post(
        _cfg("X_TOKEN_URL", X_TOKEN_URL),
        {
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": callback_url("x"),
            "code_verifier": verifier,
            "client_id": client_id,
        },
        headers={
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {basic}",
        },
    )
    if response.status_code != 200:
        _token_error("x", response)
        raise ValueError("x_token")
    payload = response.json()
    if not payload.get("access_token"):
        raise ValueError("x_token")
    return payload


def fetch_x_profile(access_token: str) -> dict:
    response = http_get(
        _cfg("X_USER_URL", X_USER_URL),
        headers={"Authorization": f"Bearer {access_token}"},
        params={"user.fields": "id,name,username,confirmed_email"},
    )
    if response.status_code != 200:
        log.warning("X userinfo failed (status %s)", response.status_code)
        raise ValueError("x_userinfo")
    payload = response.json()
    data = payload.get("data") or payload
    user_id = str(data.get("id") or "")
    if not user_id:
        raise ValueError("x_userinfo")
    name = (data.get("name") or data.get("username") or "X user").strip()[:80]
    confirmed = (data.get("confirmed_email") or "").strip().lower() or None
    fallback = (data.get("email") or "").strip().lower() or None
    return {
        "provider": "x",
        "provider_user_id": user_id,
        "email": confirmed,
        "email_verified": bool(confirmed),
        "display_name": name or "X user",
        "raw_email": confirmed or fallback,
        "username": data.get("username") or "",
    }


def mock_profile(provider: str) -> dict:
    """Deterministic local profile used only when OAUTH_MOCK is on."""
    if provider == "google":
        return {
            "provider": "google",
            "provider_user_id": "mock-google-1",
            "email": "amara.okafor@example.org",
            "email_verified": True,
            "display_name": "Amara Okafor",
            "raw_email": "amara.okafor@example.org",
        }
    return {
        "provider": "x",
        "provider_user_id": "mock-x-1",
        "email": None,
        "email_verified": False,
        "display_name": "Amara Okafor",
        "raw_email": None,
        "username": "amaraokafor",
    }


def placeholder_email(provider: str, provider_user_id: str) -> str:
    safe_id = "".join(ch for ch in str(provider_user_id) if ch.isalnum() or ch in ("-", "_"))[:80] or "user"
    return f"{provider}.{safe_id}@noreply.invalid"


def is_placeholder_email(email: str | None) -> bool:
    return bool(email) and str(email).endswith("@noreply.invalid")
