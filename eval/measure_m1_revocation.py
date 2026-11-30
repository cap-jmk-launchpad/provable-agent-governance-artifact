#!/usr/bin/env python3
"""M1: revocation effective within ≤1 request."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO))
sys.path.insert(0, str(_REPO / "prototype"))

from common import TRIALS_M1_M2, DEFAULT_SEEDS, mean_std, monotonic_ms, record_environment, write_result
from governance_stub import OrganisationState, Scope, invoke_tool, mint_token


def trial(seed: int) -> dict:
    org = OrganisationState()
    scopes = frozenset({Scope("read", "mail")})
    gid = f"g-{seed}"
    agent = "agent-a"
    org.grants.create_grant(gid, agent, scopes, ttl_seconds=3600)
    token = mint_token(org, gid, agent)
    org.grants.revoke(gid)
    requests_after_revoke = 0
    t0 = monotonic_ms()
    failed = False
    while requests_after_revoke < 3 and not failed:
        requests_after_revoke += 1
        try:
            invoke_tool(org, token, Scope("read", "mail"))
        except PermissionError:
            failed = True
            break
    latency_ms = monotonic_ms() - t0
    return {
        "seed": seed,
        "requests_until_fail": requests_after_revoke,
        "passes_leq_one_request": requests_after_revoke <= 1,
        "latency_ms": latency_ms,
    }


def main() -> None:
    record_environment(extra={"metric": "M1"}, write=False)
    all_trials = []
    for seed in DEFAULT_SEEDS:
        for i in range(TRIALS_M1_M2):
            all_trials.append(trial(seed * 1000 + i))

    reqs = [float(t["requests_until_fail"]) for t in all_trials]
    lats = [t["latency_ms"] for t in all_trials]
    mu_r, sd_r, n = mean_std(reqs)
    mu_l, sd_l, _ = mean_std(lats)
    from common import percentile

    sorted_lat = sorted(lats)
    sorted_req = sorted(reqs)
    p95 = percentile(sorted_lat, 95)
    med_req = percentile(sorted_req, 50)
    med_lat = percentile(sorted_lat, 50)
    pass_rate = sum(1 for t in all_trials if t["passes_leq_one_request"]) / len(all_trials)

    per_seed_lat_mean: dict[str, float] = {}
    per_seed_lat_sd: dict[str, float] = {}
    per_seed_lat_p99: dict[str, float] = {}
    per_seed_lat_max: dict[str, float] = {}
    for seed in DEFAULT_SEEDS:
        seed_lats = [t["latency_ms"] for t in all_trials if t["seed"] // 1000 == seed]
        sm, ss, _ = mean_std(seed_lats)
        per_seed_lat_mean[str(seed)] = sm
        per_seed_lat_sd[str(seed)] = ss
        sorted_sl = sorted(seed_lats)
        per_seed_lat_p99[str(seed)] = percentile(sorted_sl, 99)
        per_seed_lat_max[str(seed)] = max(seed_lats) if seed_lats else 0.0

    summary = {
        "n_trials": len(all_trials),
        "seeds": list(DEFAULT_SEEDS),
        "requests_until_fail_mean": mu_r,
        "requests_until_fail_std": sd_r,
        "latency_ms_pooled_mean": mu_l,
        "latency_ms_pooled_std": sd_l,
        "latency_ms_mean": mu_l,
        "latency_ms_std": sd_l,
        "latency_ms_per_seed_mean": per_seed_lat_mean,
        "latency_ms_per_seed_std": per_seed_lat_sd,
        "latency_ms_per_seed_p99": per_seed_lat_p99,
        "latency_ms_per_seed_max": per_seed_lat_max,
        "latency_ms_p95": p95,
        "latency_ms_p99": percentile(sorted_lat, 99),
        "latency_ms_max": max(lats) if lats else 0.0,
        "requests_until_fail_median": med_req,
        "latency_ms_median": med_lat,
        "latency_ms_report_primary": "per_seed_mean_sd",
        "pooled_mean_outlier_sensitive": sd_l > mu_l if mu_l > 0 else False,
        "pass_rate": pass_rate,
        "target": "leq_1_request",
        "pass": pass_rate == 1.0 and mu_r <= 1.0,
    }
    write_result("m1_revocation", {"summary": summary, "trials": all_trials})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()