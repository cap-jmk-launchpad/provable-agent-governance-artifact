"""Obsevia-style independent audit-chain verification (viewer mock, not UI)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "prototype"))
from governance_stub import HashChainedAuditLog  # noqa: E402


def export_chain(log: HashChainedAuditLog) -> list[dict[str, Any]]:
    return [
        {
            "seq": e.seq,
            "payload": e.payload,
            "prev_hash": e.prev_hash,
            "entry_hash": e.entry_hash,
        }
        for e in log._entries
    ]


def replay_verify(exported: list[dict[str, Any]]) -> bool:
    genesis = hashlib.sha256(b"genesis").hexdigest()
    prev = genesis
    for row in exported:
        blob = json.dumps(
            {"seq": row["seq"], "payload": row["payload"], "prev_hash": row["prev_hash"]},
            sort_keys=True,
        ).encode()
        if row["prev_hash"] != prev:
            return False
        if hashlib.sha256(blob).hexdigest() != row["entry_hash"]:
            return False
        prev = row["entry_hash"]
    return True