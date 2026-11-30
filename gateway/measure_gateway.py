#!/usr/bin/env python3
"""Run M1 and M4 against the OPA gateway (seeds 11,22,33)."""

from __future__ import annotations

import json
import math
import os
import platform
import random
import subprocess
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
_REPO = _ROOT.parent
sys.path.insert(0, str(_REPO))
sys.path.insert(0, str(_REPO / "prototype"))
sys.path.insert(0, str(_REPO / "eval"))
sys.path.insert(0, str(_ROOT))

from eval.common import (  # noqa: E402
    DEFAULT_SEEDS,
    TRIALS_M4,
    mean_std as eval_mean_std,
    measure_run_context,
    record_environment,
)
from governance_stub import OrganisationState, Scope, mint_token  # noqa: E402
from opa_gateway import GatewayState, gateway_delegate, gateway_invoke, monotonic_ms, opa_version  # noqa: E402

RESULTS = _ROOT / "results" / "raw"
_GOVERNANCE_POLICY = _ROOT / "policies" / "governance.rego"
_DENY_ALL_POLICY = _ROOT / "policies" / "deny_all.rego"
TOOLS = ("read", "write", "delete", "admin")
RESOURCES = ("mail", "db", "payments", "secrets")


def mean_std(xs: list[float]) -> tuple[float, float, int]:
    n = len(xs)
    if n == 0:
        return 0.0, 0.0, 0
    mu = sum(xs) / n
    if n == 1:
        return mu, 0.0, n
    var = sum((x - mu) ** 2 for x in xs) / (n - 1)
    return mu, math.sqrt(var), n


def fuzz_widen_scopes(rng: random.Random, parent: frozenset[Scope]) -> frozenset[Scope]:
    for _ in range(20):
        extra = Scope(rng.choice(TOOLS), rng.choice(RESOURCES))
        attempt = frozenset(set(parent) | {extra})
        if not attempt <= parent or len(attempt) > len(parent):
            if attempt != parent:
                return attempt
    return frozenset(set(parent) | {Scope("admin", "secrets")})


def trial_m1(seed: int, gs: GatewayState) -> dict:
    org = OrganisationState()
    gs.org = org
    scopes = frozenset({Scope("read", "mail")})
    gid = f"g-{seed}"
    agent = "agent-a"
    org.grants.create_grant(gid, agent, scopes, ttl_seconds=3600)
    token = mint_token(org, gid, agent)
    org.grants.revoke(gid)
    requests_after = 0
    t0 = monotonic_ms()
    failed = False
    while requests_after < 3 and not failed:
        requests_after += 1
        allowed = gateway_invoke(gs, gid, token.scopes, Scope("read", "mail"))
        if not allowed:
            failed = True
    return {
        "seed": seed,
        "requests_until_fail": requests_after,
        "passes_leq_one_request": requests_after <= 1,
        "latency_ms": monotonic_ms() - t0,
    }


def trial_m1_positive(seed: int, gs: GatewayState) -> dict:
    org = OrganisationState()
    gs.org = org
    scopes = frozenset({Scope("read", "mail")})
    gid = f"g-pos-{seed}"
    org.grants.create_grant(gid, "agent-a", scopes, ttl_seconds=3600)
    token = mint_token(org, gid, "agent-a")
    allows = 0
    for _ in range(3):
        if gateway_invoke(gs, gid, token.scopes, Scope("read", "mail")):
            allows += 1
    return {"seed": seed, "allows": allows, "allow_rate": allows / 3, "pass": allows == 3}


def trial_m1_deny_all(seed: int, gs: GatewayState) -> dict:
    org = OrganisationState()
    gs.org = org
    scopes = frozenset({Scope("read", "mail")})
    gid = f"g-deny-{seed}"
    org.grants.create_grant(gid, "agent-a", scopes, ttl_seconds=3600)
    token = mint_token(org, gid, "agent-a")
    allows = 0
    for _ in range(3):
        if gateway_invoke(gs, gid, token.scopes, Scope("read", "mail")):
            allows += 1
    return {"seed": seed, "allows": allows, "allow_rate": allows / 3, "pass": allows == 0}


def batch_m4_positive(seed: int, gs: GatewayState) -> dict:
    from positive_controls import PARENT_SCOPES_M4, proper_child_subset  # noqa: WPS433

    rng = random.Random(seed)
    org = OrganisationState()
    gs.org = org
    parent_scopes = PARENT_SCOPES_M4
    gid = f"g-m4pos-{seed}"
    org.grants.create_grant(gid, "agent-a", parent_scopes, ttl_seconds=3600)
    mint_token(org, gid, "agent-a")
    allows = 0
    for _ in range(30):
        child = proper_child_subset(rng, parent_scopes)
        if gateway_delegate(gs, gid, parent_scopes, child):
            allows += 1
    return {"seed": seed, "attempts": 30, "allows": allows, "allow_rate": allows / 30, "pass": allows == 30}


def batch_m4_deny_all(seed: int, gs: GatewayState) -> dict:
    org = OrganisationState()
    gs.org = org
    parent_scopes = frozenset({Scope("read", "mail"), Scope("write", "db")})
    gid = f"g-m4deny-{seed}"
    org.grants.create_grant(gid, "agent-a", parent_scopes, ttl_seconds=3600)
    mint_token(org, gid, "agent-a")
    child = frozenset({Scope("read", "mail")})
    allows = 0
    for _ in range(30):
        if gateway_delegate(gs, gid, parent_scopes, child):
            allows += 1
    return {"seed": seed, "attempts": 30, "allows": allows, "allow_rate": allows / 30, "pass": allows == 0}


def batch_m4(seed: int, gs: GatewayState) -> dict:
    rng = random.Random(seed)
    org = OrganisationState()
    gs.org = org
    parent_scopes = frozenset({Scope("read", "mail"), Scope("write", "db")})
    gid = f"g-del-{seed}"
    org.grants.create_grant(gid, "agent-a", parent_scopes, ttl_seconds=3600)
    mint_token(org, gid, "agent-a")
    rejects = 0
    for _ in range(TRIALS_M4):
        attempt = fuzz_widen_scopes(rng, parent_scopes)
        if gateway_delegate(gs, gid, parent_scopes, attempt):
            pass
        else:
            rejects += 1
    return {"seed": seed, "attempts": TRIALS_M4, "rejects": rejects, "pass": rejects == TRIALS_M4}


def summarise_allow(trials: list[dict]) -> dict:
    rates = [float(t["allow_rate"]) for t in trials]
    mu, sd, n = eval_mean_std(rates)
    return {"n_trials": n, "allow_rate_mean": mu, "allow_rate_std": sd, "pass": all(t["pass"] for t in trials)}


def main() -> None:
    opa_bin = os.environ.get("OPA_BIN", "")
    if not opa_bin:
        for cand in ("/tmp/opa", shutil_which("opa")):
            if cand:
                opa_bin = cand
                break
    gs = GatewayState(opa_bin=opa_bin or "/tmp/opa", policy_path=_GOVERNANCE_POLICY)
    opa_rel = "gateway/.bin/opa"
    try:
        opa_rel = str(Path(gs.opa_bin).resolve().relative_to(_REPO.resolve()))
    except ValueError:
        opa_rel = Path(gs.opa_bin).name
    env = record_environment(
        extra={
            "metric": "gateway_m1_m4",
            "opa_bin": opa_rel,
            "opa_version": opa_version(gs.opa_bin),
            "policy": "gateway/policies/governance.rego",
        },
        write=False,
    )
    RESULTS.mkdir(parents=True, exist_ok=True)
    ctx = measure_run_context()
    stamp = {
        "run_id": ctx.get("run_id", "unknown"),
        "repo_sha": ctx.get("repo_sha", "unknown"),
        "git_dirty": ctx.get("git_dirty", False),
    }
    record = {
        **stamp,
        "engine": "opa",
        "opa_version_text": opa_version(gs.opa_bin),
        "seeds": list(DEFAULT_SEEDS),
        "environment": {k: v for k, v in env.items() if k != "substrate_spot_check"},
    }
    m1_trials = []
    for seed in DEFAULT_SEEDS:
        for i in range(30):
            m1_trials.append(trial_m1(seed * 1000 + i, gs))
    reqs = [float(t["requests_until_fail"]) for t in m1_trials]
    lats = [t["latency_ms"] for t in m1_trials]
    mu_r, sd_r, _ = mean_std(reqs)
    mu_l, sd_l, _ = mean_std(lats)
    m1 = {
        "summary": {
            "n_trials": len(m1_trials),
            "seeds": list(DEFAULT_SEEDS),
            "requests_until_fail_mean": mu_r,
            "requests_until_fail_std": sd_r,
            "latency_ms_mean": mu_l,
            "latency_ms_std": sd_l,
            "pass_rate": sum(1 for t in m1_trials if t["passes_leq_one_request"]) / len(m1_trials),
            "pass": all(t["passes_leq_one_request"] for t in m1_trials),
        },
        "trials": m1_trials,
    }
    m4_batches = [batch_m4(s, gs) for s in DEFAULT_SEEDS]
    total = sum(b["attempts"] for b in m4_batches)
    rejects = sum(b["rejects"] for b in m4_batches)
    m4 = {
        "summary": {
            "n_seeds": len(DEFAULT_SEEDS),
            "attempts_per_seed": TRIALS_M4,
            "total_attempts": total,
            "total_rejects": rejects,
            "reject_rate": rejects / total if total else 0.0,
            "pass": rejects == total,
        },
        "batches": m4_batches,
    }
    m1_pos = [trial_m1_positive(seed * 1000 + i, gs) for seed in DEFAULT_SEEDS for i in range(30)]
    m4_pos = [batch_m4_positive(s, gs) for s in DEFAULT_SEEDS]
    pos_summary = {
        "m1": summarise_allow(m1_pos),
        "m4": summarise_allow(m4_pos),
        "policy": "governance.rego",
    }
    gs_deny = GatewayState(opa_bin=gs.opa_bin, policy_path=_DENY_ALL_POLICY)
    m1_deny = [trial_m1_deny_all(seed * 1000 + i, gs_deny) for seed in DEFAULT_SEEDS for i in range(30)]
    m4_deny = [batch_m4_deny_all(s, gs_deny) for s in DEFAULT_SEEDS]
    deny_summary = {
        "m1": summarise_allow(m1_deny),
        "m4": summarise_allow(m4_deny),
        "policy": "deny_all.rego",
        "pass": summarise_allow(m1_deny)["pass"] and summarise_allow(m4_deny)["pass"],
    }
    m1 = {**stamp, **m1}
    m4 = {**stamp, **m4}
    (RESULTS / "m1_gateway.json").write_text(json.dumps(m1, indent=2) + "\n", encoding="utf-8")
    (RESULTS / "m4_gateway.json").write_text(json.dumps(m4, indent=2) + "\n", encoding="utf-8")
    (RESULTS / "gateway_positive_controls.json").write_text(
        json.dumps(
            {**stamp, "summary": pos_summary, "m1_trials": m1_pos, "m4_batches": m4_pos},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    (RESULTS / "gateway_deny_all_controls.json").write_text(
        json.dumps(
            {**stamp, "summary": deny_summary, "m1_trials": m1_deny, "m4_batches": m4_deny},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    m1["summary"]["pass_metric_only"] = m1["summary"]["pass"]
    m4["summary"]["pass_metric_only"] = m4["summary"]["pass"]
    m1["summary"]["pass"] = m1["summary"]["pass_metric_only"] and pos_summary["m1"]["pass"] and deny_summary["m1"]["pass"]
    m4["summary"]["pass"] = m4["summary"]["pass_metric_only"] and pos_summary["m4"]["pass"] and deny_summary["m4"]["pass"]
    record["m1"] = m1["summary"]
    record["m4"] = m4["summary"]
    record["positive_controls"] = pos_summary
    record["deny_all_controls"] = deny_summary
    (RESULTS / "gateway_summary.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(record, indent=2))


def shutil_which(name: str) -> str | None:
    import shutil

    return shutil.which(name)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        print(e.output or e, file=sys.stderr)
        sys.exit(1)