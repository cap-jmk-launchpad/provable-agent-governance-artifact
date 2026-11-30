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
    record_environment(extra={"metric": "M2"})
    trials = []
    for seed in DEFAULT_SEEDS:
        for i in range(TRIALS_M1_M2):
            trials.append(trial(seed * 1000 + i))

    lats = [t["halt_to_reject_s"] for t in trials if t["reject_observed"]]
    mu, sd, n = mean_std(lats)
    p95 = percentile(sorted(lats), 95)
    med = percentile(sorted(lats), 50)
    pass_rate = sum(1 for t in trials if t["pass_leq_10s"]) / len(trials)

    summary = {
        "n_trials": len(trials),
        "seeds": list(DEFAULT_SEEDS),
        "halt_to_reject_s_mean": mu,
        "halt_to_reject_s_std": sd,
        "halt_to_reject_s_p95": p95,
        "halt_to_reject_s_median": med,
        "pass_rate": pass_rate,
        "target": "leq_10s",
        "pass": pass_rate == 1.0 and p95 <= 10.0,
    }
    write_result("m2_halt", {"summary": summary, "trials": trials})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()