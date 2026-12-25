"""Sealed API keys: how a member's key gets from the site to one scoring run.

Lifecycle (no server, $0):
1. The site encrypts the member's key in the browser with the editors' PUBLIC
   key, bound to that member and brief ("aad"). Only the sealed text is stored.
2. The scoring job (GitHub Actions or Modal) holds the PRIVATE key as a secret.
   It opens the sealed key inside the job, gives it to the gateway only, and
   never writes it to disk, logs or results.
3. The build in the sandbox never sees it: it gets a one-run token instead.
4. Sealed keys are deleted when the brief's final ranking is published (or at
   once if the member asks).

A sealed key opened with the wrong member or brief fails, so a sealed key
can't be reused for someone else's run.

Format: "aae2.<ephemeral public key>.<nonce>.<ciphertext>", base64url parts.
Crypto: X25519 + HKDF-SHA256 + AES-256-GCM, all available in browsers' Web
Crypto, so the site can seal a key without any library (the `cryptography`
package on our side, editors only). Builders never need this module.
A new key pair is made for each brief, so one leaked private key can't open
another brief's sealed keys.
"""
from __future__ import annotations

import base64
import os

PREFIX = "aae2"
INFO = b"appliedaiengineer.ai key vault v1"


def _b64e(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _crypto():
    try:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("the key vault needs `pip install cryptography` (editors only)") from e
    return hashes, serialization, X25519PrivateKey, X25519PublicKey, AESGCM, HKDF


def aad_for(member: str, brief: str) -> bytes:
    return f"aae-key|{member}|{brief}".encode()


def new_keypair() -> tuple[str, str]:
    """Returns (private_key, public_key), both base64url. Keep the private key in
    the scoring repo's secrets only."""
    _, serialization, X25519PrivateKey, *_ = _crypto()
    priv = X25519PrivateKey.generate()
    raw = serialization.Encoding.Raw
    return (_b64e(priv.private_bytes(raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())),
            _b64e(priv.public_key().public_bytes(raw, serialization.PublicFormat.Raw)))


def _key(shared: bytes, eph_pub: bytes, rcpt_pub: bytes) -> bytes:
    hashes, _, _, _, _, HKDF = _crypto()
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=eph_pub + rcpt_pub, info=INFO).derive(shared)


def seal(public_key: str, secret: str, aad: bytes) -> str:
    _, serialization, X25519PrivateKey, X25519PublicKey, AESGCM, _ = _crypto()
    rcpt_pub = _b64d(public_key)
    eph = X25519PrivateKey.generate()
    eph_pub = eph.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    k = _key(eph.exchange(X25519PublicKey.from_public_bytes(rcpt_pub)), eph_pub, rcpt_pub)
    nonce = os.urandom(12)
    ct = AESGCM(k).encrypt(nonce, secret.encode(), aad)
    return ".".join([PREFIX, _b64e(eph_pub), _b64e(nonce), _b64e(ct)])


def open_sealed(private_key: str, token: str, aad: bytes) -> str:
    _, serialization, X25519PrivateKey, X25519PublicKey, AESGCM, _ = _crypto()
    try:
        prefix, eph_b, nonce_b, ct_b = token.split(".")
    except ValueError:
        raise ValueError("not a sealed key") from None
    if prefix != PREFIX:
        raise ValueError("unknown sealed key version")
    priv = X25519PrivateKey.from_private_bytes(_b64d(private_key))
    rcpt_pub = priv.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    eph_pub = _b64d(eph_b)
    k = _key(priv.exchange(X25519PublicKey.from_public_bytes(eph_pub)), eph_pub, rcpt_pub)
    try:
        return AESGCM(k).decrypt(_b64d(nonce_b), _b64d(ct_b), aad).decode()
    except Exception:
        raise ValueError("sealed key can't be opened (wrong private key, member or brief)") from None
