"""
Lightweight email/password auth built on top of Firestore.

We do NOT use Firebase Authentication itself, because the project wants a
custom SMTP-based password-reset flow. Instead:

- Users live in the Firestore "users" collection, keyed by a generated id,
  with a salted password hash (Werkzeug's PBKDF2 implementation).
- A JWT (signed with JWT_SECRET) is issued on login/register and sent as
  a Bearer token on subsequent requests.
"""

import os
import time
import uuid
from functools import wraps

import jwt
from flask import g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

JWT_SECRET = os.environ.get("JWT_SECRET", "dev-secret-change-me")
JWT_ALGORITHM = "HS256"
JWT_EXPIRY_SECONDS = int(os.environ.get("JWT_EXPIRY_SECONDS", 60 * 60 * 24 * 7))  # 7 days


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, password)


def new_id() -> str:
    return uuid.uuid4().hex


def issue_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "iat": int(time.time()),
        "exp": int(time.time()) + JWT_EXPIRY_SECONDS,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None


def _extract_token():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[len("Bearer "):].strip()
    return None


def get_current_user():
    """
    Returns the decoded token payload (dict with 'sub'/'email') if the
    request carries a valid Bearer token, otherwise None. Never raises -
    used for endpoints (like /summarize) that behave differently for
    logged-in vs. guest users but don't require login.
    """
    token = _extract_token()
    if not token:
        return None
    return decode_token(token)


def require_auth(fn):
    """Decorator for endpoints that must have a logged-in user."""

    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = get_current_user()
        if not user:
            return jsonify({"error": "Authentication required."}), 401
        g.user = user
        return fn(*args, **kwargs)

    return wrapper