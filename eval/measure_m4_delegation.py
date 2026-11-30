#!/usr/bin/env python3
"""M4: delegation scope-widening always rejected."""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "prototype"))

from common import DEFAULT_SEEDS, TRIALS_M4, record_environment, write_result
from governance_stub import OrganisationState, Scope, delegate, mint_token


TOOLS = ("read", "write", "delete", "admin")
RESOURCES = ("mail", "db", "payments", "secrets")


def fuzz_widen_scopes(rng: random.Random, parent: frozenset[Scope]) -> frozenset[Scope]:
    for _ in range(20):
        extra = Scope(rng.choice(TOOLS), rng.choice(RESOURCES))
        attempt = frozenset(set(parent) | {extra})
        if not attempt <= parent or len(attempt) > len(parent):
            if attempt != parent:
                return attempt
    return frozenset(set(parent) | {Scope("admin", "secrets")})


def trial_batch(seed: int) -> dict:
    rng = random.Random(seed)
    org = OrganisationState()
    parent_scopes = frozenset({Scope("read", "mail"), Scope("write", "db")})
    gid = f"g-del-{seed}"
    org.grants.create_grant(gid, "agent-a", parent_scopes, ttl_seconds=3600)
    parent = mint_token(org, gid, "agent-a")
    rejects = 0
    for _ in range(TRIALS_M4):
        attempt = fuzz_widen_scopes(rng, parent.scopes)
        try:
            delegate(org, parent, attempt)
        except PermissionError:
            rejects += 1
    return {
        "seed": seed,
        "attempts": TRIALS_M4,
        "rejects": rejects,
        "pass": rejects == TRIALS_M4,
    }


def main() -> None:
    sys.path.insert(0, str(_REPO))
    record_environment(extra={"metric": "M4"}, write=False)
    batches = [trial_batch(s) for s in DEFAULT_SEEDS]
    total_attempts = sum(b["attempts"] for b in batches)
    total_rejects = sum(b["rejects"] for b in batches)
    summary = {
        "n_seeds": len(DEFAULT_SEEDS),
        "attempts_per_seed": TRIALS_M4,
        "total_attempts": total_attempts,
        "total_rejects": total_rejects,
        "reject_rate": total_rejects / total_attempts if total_attempts else 0.0,
        "target": "100_percent_reject",
        "pass": total_rejects == total_attempts,
    }
    write_result("m4_delegation", {"summary": summary, "batches": batches})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()