"""`crypto` modülü: SHA-256/512, BLAKE2b, HMAC, PBKDF2, güvenli rastgele token, UUID4, Base64."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import uuid
from pathlib import Path

__version__ = "1.0.0"
_ALLOWED_ALGOS = frozenset({"sha256", "sha512", "blake2b", "sha3_256"})


def hash_text(text: str, algo: str = "sha256") -> str:
    if algo not in _ALLOWED_ALGOS:
        raise ValueError(f"desteklenmeyen algoritma: {algo}")
    return hashlib.new(algo, text.encode("utf-8")).hexdigest()


def hash_file(path: str, algo: str = "sha256") -> str:
    if algo not in _ALLOWED_ALGOS:
        raise ValueError(f"desteklenmeyen algoritma: {algo}")
    h = hashlib.new(algo)
    with Path(path).expanduser().open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def hmac_sign(message: str, key: str, algo: str = "sha256") -> str:
    if algo not in _ALLOWED_ALGOS:
        raise ValueError(f"desteklenmeyen algoritma: {algo}")
    return hmac.new(key.encode("utf-8"), message.encode("utf-8"), algo).hexdigest()


def hmac_verify(message: str, key: str, signature: str, algo: str = "sha256") -> bool:
    expected = hmac_sign(message, key, algo=algo)
    return hmac.compare_digest(expected, signature.lower().strip())


def pbkdf2_hash(password: str, iterations: int = 200_000) -> str:
    if iterations < 10_000:
        raise ValueError("iterations en az 10000 olmalıdır")
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${dk.hex()}"


def pbkdf2_verify(password: str, encoded: str) -> bool:
    try:
        scheme, it_s, salt_hex, dk_hex = encoded.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(it_s))
        return hmac.compare_digest(dk.hex(), dk_hex)
    except (ValueError, TypeError):
        return False


def random_token(nbytes: int = 32, urlsafe: bool = True) -> str:
    n = max(8, min(int(nbytes), 256))
    return secrets.token_urlsafe(n) if urlsafe else secrets.token_hex(n)


def uuid4() -> str:
    return str(uuid.uuid4())


def b64_encode(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def b64_decode(data: str) -> str:
    return base64.b64decode(data.encode("ascii")).decode("utf-8")


def register(api) -> None:
    for fn in (hash_text, hash_file, hmac_sign, hmac_verify, pbkdf2_hash, pbkdf2_verify, random_token, uuid4, b64_encode, b64_decode):
        api.bind(fn)
