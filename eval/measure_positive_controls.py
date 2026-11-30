#!/usr/bin/env python3
"""M1/M4 positive and deny-all controls (3 seeds, 30 trials each)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO))
sys.path.insert(0, str(_REPO / "prototype"))

from common import DEFAULT_SEEDS, TRIALS_M1_M2, mean_std, record_environment, write_result  # noqa: E402
from combined_pass import patch_stub_m1_m4  # noqa: E402
from positive_controls import (  # noqa: E402
    m1_deny_all_trial,
    m1_positive_trial,
    m4_deny_all_batch,
    m4_positive_batch,
)


def summarise_allow(trials: list[dict], key: str = "allow_rate") -> dict:
    rates = [float(t[key]) for t in trials]
    mu, sd, n = mean_std(rates)
    return {
        "n_trials": n,
        "allow_rate_mean": mu,
        "allow_rate_std": sd,
        "pass": all(t["pass"] for t in trials),
    }


def main() -> None:
    record_environment(extra={"metric": "positive_controls"}, write=False)

    m1_pos = []
    m1_deny = []
    for seed in DEFAULT_SEEDS:
        for i in range(TRIALS_M1_M2):
            m1_pos.append(m1_positive_trial(seed * 1000 + i))
            m1_deny.append(m1_deny_all_trial(seed * 1000 + i))

    m4_pos = [m4_positive_batch(s) for s in DEFAULT_SEEDS]
    m4_deny = [m4_deny_all_batch(s) for s in DEFAULT_SEEDS]

    write_result(
        "m1_positive",
        {"summary": {**summarise_allow(m1_pos), "seeds": list(DEFAULT_SEEDS)}, "trials": m1_pos},
    )
    write_result(
        "m1_deny_all",
        {"summary": {**summarise_allow(m1_deny), "seeds": list(DEFAULT_SEEDS), "control": "deny_all"}, "trials": m1_deny},
    )
    write_result(
        "m4_positive",
        {"summary": {**summarise_allow(m4_pos), "n_seeds": len(DEFAULT_SEEDS)}, "batches": m4_pos},
    )
    write_result(
        "m4_deny_all",
        {
            "summary": {**summarise_allow(m4_deny), "n_seeds": len(DEFAULT_SEEDS), "control": "deny_all"},
            "batches": m4_deny,
        },
    )
    patch_stub_m1_m4()
    print(json.dumps({"m1_positive": summarise_allow(m1_pos), "m1_deny_all": summarise_allow(m1_deny)}, indent=2))


if __name__ == "__main__":
    main()