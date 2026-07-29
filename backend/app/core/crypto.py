"""Field-level encryption for sensitive off-chain values.

The blockchain tx hash is public (keccak256) and is never encrypted.
Only sensitive decoded/off-chain fields (client name, PO reference, etc.)
are encrypted at rest in the warehouse.

Demo: key derived from FIELD_ENCRYPTION_KEY env (or a local passphrase).
Prod: swap the key source for Cloud KMS / Secret Manager - only this module changes.
"""

import base64
import hashlib
from typing import Optional

from app.config import settings

_DEFAULT_PASSPHRASE = "bti-demo-local-passphrase"
_KEY_REF = "local-fernet-v1"

_fernet = None
_available = False

try:
    from cryptography.fernet import Fernet  # type: ignore

    def _derive_key() -> bytes:
        raw = settings.field_encryption_key
        if raw:
            # Accept a ready-made Fernet key.
            return raw.encode("utf-8")
        passphrase = settings.field_encryption_passphrase or _DEFAULT_PASSPHRASE
        digest = hashlib.sha256(passphrase.encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)

    _fernet = Fernet(_derive_key())
    _available = True
except Exception:
    _fernet = None
    _available = False


def is_available() -> bool:
    return _available


def key_ref() -> str:
    return _KEY_REF if _available else "plaintext"


def encrypt_field(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    text = str(value)
    if not _available or _fernet is None:
        return text
    return _fernet.encrypt(text.encode("utf-8")).decode("utf-8")


def decrypt_field(token: Optional[str]) -> Optional[str]:
    
    if token is None:
        return None
    if not _available or _fernet is None:
        return token
    try:
        return _fernet.decrypt(token.encode("utf-8")).decode("utf-8")
    except Exception:
        # Value was stored as plaintext (encryption unavailable at write time).
        return token
