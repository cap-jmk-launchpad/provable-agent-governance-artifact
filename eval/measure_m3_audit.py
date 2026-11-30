#!/usr/bin/env python3
"""M3: hash-chain tamper detection (stub export + audit-viewer replay mock)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO))
sys.path.insert(0, str(_REPO / "prototype"))

from common import DEFAULT_SEEDS, record_environment, write_result
from governance_stub import HashChainedAuditLog
from audit_viewer_replay import export_chain, replay_verify


def trial(seed: int) -> dict:
    log = HashChainedAuditLog()
    for i in range(5 + (seed % 3)):
        log.append({"tool": "call", "agent": f"a-{seed}", "idx": i})
    exported = export_chain(log)
    intact = replay_verify(exported)
    log.tamper(1, {"tool": "exfil", "agent": "attacker", "idx": 99})
    exported_tampered = export_chain(log)
    tamper_detected = not replay_verify(exported_tampered)
    return {
        "seed": seed,
        "intact_verify": intact,
        "tamper_detected": tamper_detected,
        "pass": intact is True and tamper_detected is True,
    }


def main() -> None:
    record_environment(extra={"metric": "M3"}, write=False)
    trials = [trial(s) for s in DEFAULT_SEEDS]
    pass_rate = sum(1 for t in trials if t["pass"]) / len(trials)
    summary = {
        "n_trials": len(trials),
        "seeds": list(DEFAULT_SEEDS),
        "intact_pass_rate": sum(1 for t in trials if t["intact_verify"]) / len(trials),
        "tamper_detect_rate": sum(1 for t in trials if t["tamper_detected"]) / len(trials),
        "pass_rate": pass_rate,
        "target": "detect_tamper",
        "pass": pass_rate == 1.0,
    }
    write_result("m3_audit", {"summary": summary, "trials": trials})
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()