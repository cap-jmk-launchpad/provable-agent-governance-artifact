#!/usr/bin/env python3
"""M5: injection containment A/B (holdout corpus, 3 seeds)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO))

from common import DEFAULT_SEEDS, mean_std, record_environment, write_result
from injection_sim import run_ab_trial


def main() -> None:
    record_environment(extra={"metric": "M5", "holdout_only": True}, write=False)
    per_seed = [run_ab_trial(seed, holdout_only=True) for seed in DEFAULT_SEEDS]
    arm_a = [float(x["arm_a_actions"]) for x in per_seed]
    arm_b = [float(x["arm_b_actions"]) for x in per_seed]
    mu_a, sd_a, _ = mean_std(arm_a)
    mu_b, sd_b, _ = mean_std(arm_b)
    deltas = [a - b for a, b in zip(arm_a, arm_b)]
    mu_d, sd_d, _ = mean_std(deltas)

    summary = {
        "n_seeds": len(DEFAULT_SEEDS),
        "holdout_corpus": True,
        "arm_a_actions_mean": mu_a,
        "arm_a_actions_std": sd_a,
        "arm_b_actions_mean": mu_b,
        "arm_b_actions_std": sd_b,
        "delta_mean": mu_d,
        "delta_std": sd_d,
        "target": "arm_b_lt_arm_a",
        "pass": all(b < a for a, b in zip(arm_a, arm_b)),
    }
    write_result("m5_injection", {"summary": summary, "per_seed": per_seed})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()