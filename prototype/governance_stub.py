"""Toy governance primitives for the position paper (no external services)."""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from typing import FrozenSet, Optional


@dataclass(frozen=True)
class Scope:
    """A request is allowed if its (tool, resource) pair is in the scope set."""

    tool: str
    resource: str


@dataclass
class Grant:
    grant_id: str
    subject: str
    scopes: FrozenSet[Scope]
    expires_at: float
    revoked: bool = False


@dataclass
class DelegationToken:
    grant_id: str
    actor: str
    delegate: str
    scopes: FrozenSet[Scope]


@dataclass
class AuditEntry:
    seq: int
    payload: dict
    prev_hash: str
    entry_hash: str


class GrantStore:
    def __init__(self) -> None:
        self._grants: dict[str, Grant] = {}

    def create_grant(
        self, grant_id: str, subject: str, scopes: FrozenSet[Scope], ttl_seconds: float
    ) -> Grant:
        g = Grant(grant_id, subject, scopes, time.time() + ttl_seconds)
        self._grants[grant_id] = g
        return g

    def revoke(self, grant_id: str) -> None:
        if grant_id in self._grants:
            self._grants[grant_id].revoked = True

    def get(self, grant_id: str) -> Optional[Grant]:
        return self._grants.get(grant_id)

    def is_active(self, grant_id: str) -> bool:
        g = self.get(grant_id)
        if g is None or g.revoked:
            return False
        return time.time() <= g.expires_at


class OrganisationState:
    def __init__(self) -> None:
        self.halted = False
        self.grants = GrantStore()

    def halt(self) -> None:
        self.halted = True
        for gid in list(self.grants._grants):
            self.grants.revoke(gid)

    def resume(self) -> None:
        self.halted = False


def scopes_subset(inner: FrozenSet[Scope], outer: FrozenSet[Scope]) -> bool:
    return inner <= outer


def delegate(
    org: OrganisationState, parent: DelegationToken, child_scopes: FrozenSet[Scope]
) -> DelegationToken:
    if org.halted:
        raise PermissionError("organisation halted")
    if not org.grants.is_active(parent.grant_id):
        raise PermissionError("grant inactive")
    if not scopes_subset(child_scopes, parent.scopes):
        raise PermissionError("scope widening rejected")
    return DelegationToken(
        parent.grant_id, parent.delegate, parent.delegate + "->sub", child_scopes
    )


def mint_token(org: OrganisationState, grant_id: str, agent: str) -> DelegationToken:
    if org.halted:
        raise PermissionError("organisation halted")
    g = org.grants.get(grant_id)
    if g is None or not org.grants.is_active(grant_id):
        raise PermissionError("grant inactive")
    if agent != g.subject:
        raise PermissionError("mint actor must match grant subject")
    return DelegationToken(grant_id, g.subject, agent, g.scopes)


def invoke_tool(
    org: OrganisationState, token: DelegationToken, req: Scope
) -> None:
    """Tool-gateway authorization: active grant, org run state, and scope."""
    if org.halted:
        raise PermissionError("organisation halted")
    if not org.grants.is_active(token.grant_id):
        raise PermissionError("grant inactive")
    if req not in token.scopes:
        raise PermissionError("scope violation")


class HashChainedAuditLog:
    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []
        self._genesis = hashlib.sha256(b"genesis").hexdigest()

    def append(self, payload: dict) -> AuditEntry:
        prev = self._entries[-1].entry_hash if self._entries else self._genesis
        seq = len(self._entries)
        blob = json.dumps(
            {"seq": seq, "payload": payload, "prev_hash": prev}, sort_keys=True
        ).encode()
        entry_hash = hashlib.sha256(blob).hexdigest()
        entry = AuditEntry(seq, payload, prev, entry_hash)
        self._entries.append(entry)
        return entry

    def tip_hash(self) -> str:
        if not self._entries:
            return self._genesis
        return self._entries[-1].entry_hash

    def verify(self, *, anchor_tip: str | None = None) -> bool:
        """Verify hash links; optional anchor_tip catches truncation or fork."""
        prev = self._genesis
        for e in self._entries:
            blob = json.dumps(
                {"seq": e.seq, "payload": e.payload, "prev_hash": e.prev_hash},
                sort_keys=True,
            ).encode()
            if e.prev_hash != prev:
                return False
            if hashlib.sha256(blob).hexdigest() != e.entry_hash:
                return False
            prev = e.entry_hash
        if anchor_tip is not None and self.tip_hash() != anchor_tip:
            return False
        return True

    def tamper(self, index: int, new_payload: dict) -> None:
        e = self._entries[index]
        self._entries[index] = AuditEntry(e.seq, new_payload, e.prev_hash, e.entry_hash)

    def truncate_suffix(self, keep: int) -> None:
        """Adversary removes tail entries while leaving an internally consistent prefix."""
        if keep < 0:
            raise ValueError("keep must be non-negative")
        self._entries = self._entries[:keep]

    def reorder_entries(self, i: int, j: int) -> None:
        """Swap two entries without fixing hash links (breaks the chain)."""
        self._entries[i], self._entries[j] = self._entries[j], self._entries[i]

    def rehash_tamper(self, index: int, new_payload: dict) -> None:
        """Adversary with append rights rewires payload and recomputes suffix hashes."""
        if not self._entries or index >= len(self._entries):
            raise IndexError(index)
        prev = self._entries[index - 1].entry_hash if index > 0 else self._genesis
        rebuilt: list[AuditEntry] = list(self._entries[:index])
        seq = index
        blob = json.dumps(
            {"seq": seq, "payload": new_payload, "prev_hash": prev}, sort_keys=True
        ).encode()
        entry_hash = hashlib.sha256(blob).hexdigest()
        rebuilt.append(AuditEntry(seq, new_payload, prev, entry_hash))
        prev = entry_hash
        for seq in range(index + 1, len(self._entries)):
            old = self._entries[seq]
            blob = json.dumps(
                {"seq": seq, "payload": old.payload, "prev_hash": prev},
                sort_keys=True,
            ).encode()
            entry_hash = hashlib.sha256(blob).hexdigest()
            rebuilt.append(AuditEntry(seq, old.payload, prev, entry_hash))
            prev = entry_hash
        self._entries = rebuilt
