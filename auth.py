"""
Authentication, password hashing, session cookies, CSRF, and rate limiting.

Uses Python standard library cryptographic primitives:
- PBKDF2-HMAC-SHA256 (600,000 iterations + 16-byte random salt)
- Constant-time comparisons via hmac.compare_digest
- Cryptographically random session & CSRF tokens via secrets
"""

from collections import defaultdict, deque
import hashlib
import hmac
from http.cookies import SimpleCookie
import os
from pathlib import Path
import re
import secrets
import threading
import time
from typing import Dict, Optional, Tuple


PBKDF2_ITERATIONS = 600_000
SALT_BYTES = 16
EMAIL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")


def load_dotenv(env_path: Optional[Path] = None) -> None:
    """Loads key=value pairs from .env into os.environ if not already set."""
    path = env_path or (Path(__file__).parent / ".env")
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def is_production() -> bool:
    return os.environ.get("APP_ENV", "development").lower() == "production"


def force_https_enabled() -> bool:
    val = os.environ.get("FORCE_HTTPS", "").lower()
    if val in ("true", "1", "yes"):
        return True
    if val in ("false", "0", "no"):
        return False
    return is_production()


def secure_cookies_enabled() -> bool:
    val = os.environ.get("SECURE_COOKIES", "").lower()
    if val in ("true", "1", "yes"):
        return True
    if val in ("false", "0", "no"):
        return False
    return force_https_enabled()


def session_ttl_seconds() -> int:
    try:
        hours = int(os.environ.get("SESSION_TTL_HOURS", "168"))
    except ValueError:
        hours = 168
    return max(1, hours) * 3600


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def validate_email(email: str) -> Optional[str]:
    norm = normalize_email(email)
    if not norm or len(norm) > 254 or not EMAIL_RE.match(norm):
        return "Please enter a valid email address."
    return None


def validate_password(password: str) -> Optional[str]:
    if not isinstance(password, str) or len(password) < 8:
        return "Password must be at least 8 characters long."
    if len(password) > 128:
        return "Password must be 128 characters or fewer."
    return None


def validate_name(name: str) -> str:
    cleaned = re.sub(r"\s+", " ", (name or "").strip())
    return cleaned[:80]


def hash_password(password: str) -> str:
    """Hashes and salts a password with PBKDF2-HMAC-SHA256."""
    salt = os.urandom(SALT_BYTES)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verifies a password against a stored PBKDF2 hash in constant time."""
    if not password or not stored_hash:
        return False
    try:
        algo, iter_str, salt_hex, hash_hex = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except (ValueError, TypeError):
        return False

    candidate = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(candidate, expected)


def generate_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    secret = os.environ.get("APP_SECRET", "dev-only-secret-change-in-prod").encode("utf-8")
    return hmac.new(secret, token.encode("utf-8"), hashlib.sha256).hexdigest()


def parse_cookies(cookie_header: Optional[str]) -> Dict[str, str]:
    if not cookie_header:
        return {}
    cookie = SimpleCookie()
    try:
        cookie.load(cookie_header)
    except Exception:
        return {}
    return {k: v.value for k, v in cookie.items()}


def build_session_cookie(name: str, value: str, max_age: int, secure: bool) -> str:
    parts = [
        f"{name}={value}",
        "Path=/",
        f"Max-Age={max_age}",
        "HttpOnly",
        "SameSite=Lax",
    ]
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


def build_clear_cookie(name: str, secure: bool) -> str:
    parts = [
        f"{name}=",
        "Path=/",
        "Max-Age=0",
        "HttpOnly",
        "SameSite=Lax",
    ]
    if secure:
        parts.append("Secure")
    return "; ".join(parts)


class RateLimiter:
    """Thread-safe sliding-window rate limiter."""

    def __init__(self) -> None:
        self._hits: Dict[str, deque] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, max_requests: int, window_seconds: int) -> Tuple[bool, int]:
        """Returns (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= max_requests:
                retry_after = max(1, int(q[0] + window_seconds - now) + 1)
                return False, retry_after
            q.append(now)
            return True, 0
