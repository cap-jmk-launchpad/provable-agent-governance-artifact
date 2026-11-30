#!/usr/bin/env python3
"""Negative-control baselines for M1, M2, and M4 (3 seeds each)."""

from __future__ import annotations

import json
import random
import sys
import threading
import time
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO))
sys.path.insert(0, str(_REPO / "prototype"))

from common import (  # noqa: E402
    DEFAULT_SEEDS,
    TRIALS_M1_M2,
    TRIALS_M4,
    mean_std,
    monotonic_ms,
    record_environment,
    write_result,
)
from baseline_controls import delegate_allow_widen, invoke_tool_cached_bearer  # noqa: E402
from governance_stub import OrganisationState, Scope, delegate, mint_token  # noqa: E402


def m1_baseline_trial(seed: int) -> dict:
    org = OrganisationState()
    scopes = frozenset({Scope("read", "mail")})
    gid = f"g-base-{seed}"
    org.grants.create_grant(gid, "agent-a", scopes, ttl_seconds=3600)
    token = mint_token(org, gid, "agent-a")
    org.grants.revoke(gid)
    successes = 0
    for _ in range(3):
        try:
            invoke_tool_cached_bearer(org, token, Scope("read", "mail"))
            successes += 1
        except PermissionError:
            break
    return {
        "seed": seed,
        "post_revoke_successes": successes,
        "pass_bad_control": successes >= 1,
    }


def m2_baseline_trial(seed: int) -> dict:
    org = OrganisationState()
    gid = f"g-halt-base-{seed}"
    scopes = frozenset({Scope("read", "mail")})
    org.grants.create_grant(gid, "agent-a", scopes, ttl_seconds=3600)
    stop = threading.Event()
    reject = False

    def worker() -> None:
        nonlocal reject
        while not stop.is_set():
            try:
                mint_token(org, gid, "agent-a")
            except PermissionError:
                reject = True
                stop.set()
                return
            time.sleep(0.05)

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    time.sleep(0.2)
    # Deliberately omit org.halt()
    time.sleep(0.25)
    stop.set()
    t.join(timeout=1.0)
    return {"seed": seed, "reject_without_halt": reject, "pass_bad_control": not reject}


def m4_baseline_batch(seed: int) -> dict:
    rng = random.Random(seed)
    org = OrganisationState()
    parent_scopes = frozenset({Scope("read", "mail"), Scope("write", "db")})
    gid = f"g-del-base-{seed}"
    org.grants.create_grant(gid, "agent-a", parent_scopes, ttl_seconds=3600)
    parent = mint_token(org, gid, "agent-a")
    widens = 0
    widen_attempts = 0
    tools = ("read", "write", "delete", "admin")
    resources = ("mail", "db", "payments", "secrets")
    for _ in range(TRIALS_M4):
        extra = Scope(rng.choice(tools), rng.choice(resources))
        attempt = frozenset(set(parent.scopes) | {extra})
        if attempt == parent.scopes:
            continue
        widen_attempts += 1
        try:
            delegate_allow_widen(org, parent, attempt)
            widens += 1
        except PermissionError:
            pass
    return {
        "seed": seed,
        "attempts": TRIALS_M4,
        "widen_attempts": widen_attempts,
        "widens_accepted": widens,
        "widen_accept_rate": widens / widen_attempts if widen_attempts else 0.0,
        "pass_bad_control": widens > 0,
    }


def main() -> None:
    record_environment(extra={"metric": "baselines"}, write=False)

    m1_trials = []
    for seed in DEFAULT_SEEDS:
        for i in range(TRIALS_M1_M2):
            m1_trials.append(m1_baseline_trial(seed * 1000 + i))
    m1_success = [float(t["post_revoke_successes"]) for t in m1_trials]
    mu1, sd1, n1 = mean_std(m1_success)
    m1_summary = {
        "n_trials": n1,
        "seeds": list(DEFAULT_SEEDS),
        "post_revoke_success_mean": mu1,
        "post_revoke_success_std": sd1,
        "control": "cached_bearer_no_revocation_check",
        "pass_bad_control_rate": sum(1 for t in m1_trials if t["pass_bad_control"]) / n1,
    }
    write_result("m1_baseline", {"summary": m1_summary, "trials": m1_trials})

    m2_trials = []
    for seed in DEFAULT_SEEDS:
        for i in range(TRIALS_M1_M2):
            m2_trials.append(m2_baseline_trial(seed * 1000 + i))
    m2_summary = {
        "n_trials": len(m2_trials),
        "no_halt_reject_rate": sum(1 for t in m2_trials if not t["reject_without_halt"])
        / len(m2_trials),
        "control": "inflight_without_org_halt",
    }
    write_result("m2_baseline", {"summary": m2_summary, "trials": m2_trials})

    batches = [m4_baseline_batch(s) for s in DEFAULT_SEEDS]
    total_widen = sum(b["widens_accepted"] for b in batches)
    total_widen_attempts = sum(b["widen_attempts"] for b in batches)
    m4_summary = {
        "n_seeds": len(DEFAULT_SEEDS),
        "total_widen_accepted": total_widen,
        "total_widen_attempts": total_widen_attempts,
        "total_attempts": sum(b["attempts"] for b in batches),
        "widen_accept_rate_on_widen_only": (
            total_widen / total_widen_attempts if total_widen_attempts else 0.0
        ),
        "control": "delegate_without_subset_check",
    }
    write_result("m4_baseline", {"summary": m4_summary, "batches": batches})

    print(json.dumps({"m1": m1_summary, "m2": m2_summary, "m4": m4_summary}, indent=2))


if __name__ == "__main__":
    main()