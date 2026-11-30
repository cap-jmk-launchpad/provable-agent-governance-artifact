#!/usr/bin/env python3
"""M2: halt rejects in-flight work within ≤10 s."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO))

from common import DEFAULT_SEEDS, TRIALS_M1_M2, mean_std, percentile, record_environment, write_result
from harness import run_inflight_until_halt, setup_org_with_grant


def trial(seed: int) -> dict:
    org = setup_org_with_grant(f"g-halt-{seed}")
    result = run_inflight_until_halt(org, grant_id=f"g-halt-{seed}", agent="agent-a")
    return {
        "seed": seed,
        "halt_to_reject_s": float(result["halt_to_reject_s"]),
        "reject_observed": bool(result["reject_observed"]),
        "pass_leq_10s": bool(result["reject_observed"])
        and float(result["halt_to_reject_s"]) <= 10.0,
    }


def main() -> None:
    record_environment(extra={"metric": "M2"}, write=False)
    trials = []
    for seed in DEFAULT_SEEDS:
        for i in range(TRIALS_M1_M2):
            trials.append(trial(seed * 1000 + i))

    lats = [t["halt_to_reject_s"] for t in trials if t["reject_observed"]]
    mu, sd, n = mean_std(lats)
    p95 = percentile(sorted(lats), 95)
    med = percentile(sorted(lats), 50)
    pass_rate = sum(1 for t in trials if t["pass_leq_10s"]) / len(trials)

    per_seed_mean: dict[str, float] = {}
    per_seed_sd: dict[str, float] = {}
    per_seed_p99: dict[str, float] = {}
    per_seed_max: dict[str, float] = {}
    for seed in DEFAULT_SEEDS:
        seed_lats = [
            t["halt_to_reject_s"]
            for t in trials
            if t["reject_observed"] and t["seed"] // 1000 == seed
        ]
        sm, ss, _ = mean_std(seed_lats)
        per_seed_mean[str(seed)] = sm
        per_seed_sd[str(seed)] = ss
        sorted_sl = sorted(seed_lats)
        per_seed_p99[str(seed)] = percentile(sorted_sl, 99)
        per_seed_max[str(seed)] = max(seed_lats) if seed_lats else 0.0

    summary = {
        "n_trials": len(trials),
        "seeds": list(DEFAULT_SEEDS),
        "halt_to_reject_s_pooled_mean": mu,
        "halt_to_reject_s_pooled_std": sd,
        "halt_to_reject_s_mean": mu,
        "halt_to_reject_s_std": sd,
        "halt_to_reject_s_per_seed_mean": per_seed_mean,
        "halt_to_reject_s_per_seed_std": per_seed_sd,
        "halt_to_reject_s_per_seed_p99": per_seed_p99,
        "halt_to_reject_s_per_seed_max": per_seed_max,
        "halt_to_reject_s_p95": p95,
        "halt_to_reject_s_p99": percentile(sorted(lats), 99),
        "halt_to_reject_s_max": max(lats) if lats else 0.0,
        "halt_to_reject_s_median": med,
        "halt_to_reject_s_report_primary": "per_seed_mean_sd",
        "pooled_mean_outlier_sensitive": sd > mu if mu > 0 else False,
        "pass_rate": pass_rate,
        "target": "leq_10s",
        "pass": pass_rate == 1.0 and p95 <= 10.0,
    }
    write_result("m2_halt", {"summary": summary, "trials": trials})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()