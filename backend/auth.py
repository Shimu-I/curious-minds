"""One password for the whole app. Off until you set one with: make password

The password is never stored. Only a salted scrypt hash is kept in data/auth.json, with a random
secret that signs the sign-in cookie. Wrong guesses are slowed down.
"""
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

from backend.config import get_settings

COOKIE = "twcm_session"
SESSION_SECONDS = 30 * 24 * 3600
MAX_FAILS = 5
LOCK_SECONDS = 60
MIN_LENGTH = 8
SCRYPT = {"n": 2**14, "r": 8, "p": 1}

_failures: dict[str, list[float]] = {}


def _path() -> Path:
    return get_settings().data_dir / "auth.json"


def _load() -> dict | None:
    try:
        return json.loads(_path().read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None


def is_enabled() -> bool:
    return _load() is not None


def _hash(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(password.encode("utf-8"), salt=salt, **SCRYPT)


def set_password(password: str) -> None:
    if len(password) < MIN_LENGTH:
        raise ValueError(f"Use at least {MIN_LENGTH} characters.")
    salt = secrets.token_bytes(16)
    data = {
        "salt": salt.hex(),
        "hash": _hash(password, salt).hex(),
        "secret": secrets.token_hex(32),  # changing the password signs everyone out
    }
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data), encoding="utf-8")
    os.chmod(temp, 0o600)
    temp.replace(path)


def remove_password() -> None:
    _path().unlink(missing_ok=True)


def verify(password: str) -> bool:
    data = _load()
    if data is None:
        return False
    expected = bytes.fromhex(data["hash"])
    return hmac.compare_digest(_hash(password, bytes.fromhex(data["salt"])), expected)


def _sign(secret: str, expires: int) -> str:
    return hmac.new(bytes.fromhex(secret), str(expires).encode(), hashlib.sha256).hexdigest()


def make_token() -> str:
    data = _load()
    assert data is not None
    expires = int(time.time()) + SESSION_SECONDS
    return f"{expires}.{_sign(data['secret'], expires)}"


def token_is_valid(token: str | None) -> bool:
    data = _load()
    if data is None:
        return True  # no password set: nothing to check
    if not token or "." not in token:
        return False
    stamp, _, signature = token.partition(".")
    if not stamp.isdigit() or int(stamp) < time.time():
        return False
    return hmac.compare_digest(signature, _sign(data["secret"], int(stamp)))


def locked(client: str) -> bool:
    now = time.time()
    recent = [t for t in _failures.get(client, []) if now - t < LOCK_SECONDS]
    _failures[client] = recent
    return len(recent) >= MAX_FAILS


def record_failure(client: str) -> None:
    _failures.setdefault(client, []).append(time.time())


def clear_failures(client: str) -> None:
    _failures.pop(client, None)
