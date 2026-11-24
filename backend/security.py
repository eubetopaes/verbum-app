import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timezone

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
DAY_KEY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def get_secret_key() -> bytes:
    env_secret = os.environ.get("VERBUM_SESSION_SECRET", "").strip()
    if env_secret:
        if len(env_secret) < 24 and os.environ.get("VERBUM_ENV") == "production":
            raise RuntimeError("VERBUM_SESSION_SECRET deve ter pelo menos 24 caracteres em produção.")
        return env_secret.encode("utf-8")
    if os.environ.get("VERBUM_ENV") == "production":
        raise RuntimeError("VERBUM_SESSION_SECRET obrigatório quando VERBUM_ENV=production.")
    if not hasattr(get_secret_key, "_ephemeral"):
        get_secret_key._ephemeral = secrets.token_bytes(32)
    return get_secret_key._ephemeral

def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return dk.hex(), salt.hex()

def verify_password(password: str, stored_hash: str, stored_salt: str) -> bool:
    computed, _ = hash_password(password, stored_salt)
    return hmac.compare_digest(computed, stored_hash)

def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()

def create_signed_token(user_id: int, ttl_seconds: int = 86400 * 14) -> tuple[str, int]:
    exp = int(time.time()) + ttl_seconds
    nonce = secrets.token_urlsafe(18)
    payload = json.dumps({"uid": user_id, "exp": exp, "n": nonce}, separators=(",", ":")).encode("utf-8")
    p_b64 = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
    sig = hmac.new(get_secret_key(), p_b64.encode("ascii"), hashlib.sha256).digest()
    s_b64 = base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")
    return f"{p_b64}.{s_b64}", exp

def verify_signed_token(token: str) -> dict | None:
    if not token or "." not in token:
        return None
    parts = token.split(".")
    if len(parts) != 2:
        return None
    p_b64, s_b64 = parts
    expected_sig = hmac.new(get_secret_key(), p_b64.encode("ascii"), hashlib.sha256).digest()
    expected_b64 = base64.urlsafe_b64encode(expected_sig).decode("ascii").rstrip("=")
    if not hmac.compare_digest(s_b64, expected_b64):
        return None
    try:
        padded = p_b64 + "=" * (-len(p_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None

def validate_email(email: str) -> str | None:
    if not isinstance(email, str):
        return None
    cleaned = email.strip().lower()
    if len(cleaned) > 160 or not EMAIL_RE.match(cleaned):
        return None
    return cleaned

def validate_password(password: str) -> tuple[bool, str]:
    if not isinstance(password, str) or len(password) < 8:
        return False, "A senha deve ter pelo menos 8 caracteres."
    if len(password) > 128:
        return False, "A senha excede o limite máximo permitido."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "A senha deve conter letras e números."
    return True, ""

def validate_name(name: str) -> str | None:
    if not isinstance(name, str):
        return None
    cleaned = re.sub(r"\s+", " ", name).strip()
    if len(cleaned) < 2 or len(cleaned) > 80:
        return None
    return cleaned

def validate_day_key(day_key: str) -> bool:
    return isinstance(day_key, str) and bool(DAY_KEY_RE.match(day_key))

class RateLimiter:
    def __init__(self):
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, max_requests: int, window_sec: int = 60) -> bool:
        now = time.time()
        q = self._hits[key]
        cutoff = now - window_sec
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= max_requests:
            return False
        q.append(now)
        return True

def security_headers() -> dict[str, str]:
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    }

def log_event(level: str, event: str, **fields):
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": level,
        "event": event,
        **fields,
    }
    if os.environ.get("VERBUM_QUIET_LOGS") != "1":
        print(json.dumps(record, ensure_ascii=False), flush=True)
