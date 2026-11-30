"""Ed25519-signed audit tip anchors (keys generated at runtime, never committed)."""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
)

from governance_stub import HashChainedAuditLog

# Test-fixture only: deterministic private scalar from SHA256("…"+seed). Anyone who
# knows the seed can sign — not key management; production would use vaulted keys.


def _anchor_message(tip_hash: str, entry_count: int) -> bytes:
    return json.dumps(
        {"entry_count": entry_count, "tip_hash": tip_hash, "v": 1},
        sort_keys=True,
    ).encode()


def _private_key_from_seed(seed: int) -> Ed25519PrivateKey:
    raw = hashlib.sha256(f"ed25519-audit-anchor-{seed}".encode()).digest()
    return Ed25519PrivateKey.from_private_bytes(raw)


def _public_key_b64(public_key: Ed25519PublicKey) -> str:
    return base64.b64encode(
        public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
    ).decode("ascii")


def public_key_b64_from_seed(seed: int) -> str:
    return _public_key_b64(_private_key_from_seed(seed).public_key())


@dataclass(frozen=True)
class SignedAuditAnchor:
    """Operator-published checkpoint binding tip hash and entry count."""

    tip_hash: str
    entry_count: int
    signature_b64: str
    public_key_b64: str
    version: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "tip_hash": self.tip_hash,
            "entry_count": self.entry_count,
            "signature_b64": self.signature_b64,
            "public_key_b64": self.public_key_b64,
            "v": self.version,
        }


class AuditAnchorSigner:
    def __init__(self, private_key: Ed25519PrivateKey) -> None:
        self._private_key = private_key
        self._public_key = private_key.public_key()

    @classmethod
    def from_seed(cls, seed: int) -> AuditAnchorSigner:
        return cls(_private_key_from_seed(seed))

    @property
    def operator_public_key_b64(self) -> str:
        return _public_key_b64(self._public_key)

    def sign_log(self, log: HashChainedAuditLog) -> SignedAuditAnchor:
        tip = log.tip_hash()
        count = len(log._entries)
        message = _anchor_message(tip, count)
        sig = self._private_key.sign(message)
        return SignedAuditAnchor(
            tip_hash=tip,
            entry_count=count,
            signature_b64=base64.b64encode(sig).decode("ascii"),
            public_key_b64=self.operator_public_key_b64,
        )


def verify_signed_anchor(
    log: HashChainedAuditLog,
    anchor: SignedAuditAnchor | dict[str, Any],
    *,
    operator_public_key_b64: str,
) -> bool:
    """Verify hash chain, tip/count match, and Ed25519 signature under the operator key.

    The ``public_key_b64`` field inside ``anchor`` is not trusted for verification.
    """
    data = anchor.to_dict() if isinstance(anchor, SignedAuditAnchor) else anchor
    if not log.verify():
        return False
    if log.tip_hash() != data["tip_hash"]:
        return False
    if len(log._entries) != data["entry_count"]:
        return False
    try:
        public_key = Ed25519PublicKey.from_public_bytes(
            base64.b64decode(operator_public_key_b64)
        )
        message = _anchor_message(data["tip_hash"], data["entry_count"])
        signature = base64.b64decode(data["signature_b64"])
        public_key.verify(signature, message)
    except Exception:
        return False
    return True


def verify_unsigned_anchor(
    log: HashChainedAuditLog, *, anchor_tip: str
) -> bool:
    return log.verify(anchor_tip=anchor_tip)