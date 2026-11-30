#!/usr/bin/env python3
"""
Signed vs unsigned audit anchor attack matrix (deterministic CLI).

Writes results only to --output-dir outside the repository.
"""

from __future__ import annotations

import argparse
import base64
import copy
import json
import random
import sys
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO))
sys.path.insert(0, str(_REPO / "prototype"))

from audit_anchor import (  # noqa: E402
    AuditAnchorSigner,
    SignedAuditAnchor,
    verify_signed_anchor,
    verify_unsigned_anchor,
)
from common import record_environment, write_external_result  # noqa: E402
from governance_stub import HashChainedAuditLog  # noqa: E402

ATTACKS: tuple[str, ...] = (
    "truncate_tail",
    "rewrite_payload",
    "reorder_entries",
    "rehash_rewrite",
    "adversary_rewrites_unsigned_anchor",
    "adversary_forge_signed_signature",
    "adversary_signed_key_substitution",
)

OPERATOR_ATTACKS: tuple[str, ...] = (
    "truncate_tail",
    "rewrite_payload",
    "reorder_entries",
    "rehash_rewrite",
)

ADVERSARY_ATTACKS: tuple[str, ...] = (
    "adversary_rewrites_unsigned_anchor",
    "adversary_forge_signed_signature",
    "adversary_signed_key_substitution",
)

ATTACKER_KEY_OFFSET = 1_000_000


def _build_log(rng: random.Random) -> HashChainedAuditLog:
    log = HashChainedAuditLog()
    n = 6 + rng.randint(0, 4)
    for i in range(n):
        log.append({"agent": f"a-{i}", "idx": i, "tool": "call"})
    return log


def _apply_attack(name: str, log: HashChainedAuditLog, rng: random.Random) -> None:
    if name == "truncate_tail":
        keep = max(1, len(log._entries) - (1 + rng.randint(0, 2)))
        log.truncate_suffix(keep)
        return
    if name == "rewrite_payload":
        idx = rng.randint(0, len(log._entries) - 1)
        log.tamper(idx, {"agent": "attacker", "idx": 99, "tool": "exfil"})
        return
    if name == "reorder_entries":
        i, j = rng.sample(range(len(log._entries)), 2)
        log.reorder_entries(i, j)
        return
    if name == "rehash_rewrite":
        idx = rng.randint(0, len(log._entries) - 1)
        log.rehash_tamper(idx, {"agent": "attacker", "idx": 99, "tool": "exfil"})
        return
    if name in ADVERSARY_ATTACKS:
        _apply_attack("truncate_tail", log, rng)
        return
    raise ValueError(name)


def _operator_detectors(
    log: HashChainedAuditLog,
    *,
    anchor_tip: str,
    signed: SignedAuditAnchor,
    operator_public_key_b64: str,
) -> dict[str, bool]:
    return {
        "hash_chain_only": log.verify(),
        "unsigned_anchor_tip": verify_unsigned_anchor(log, anchor_tip=anchor_tip),
        "signed_anchor_oob_key": verify_signed_anchor(
            log,
            signed,
            operator_public_key_b64=operator_public_key_b64,
        ),
    }


def _forge_signed_anchor(
    signed: SignedAuditAnchor, log: HashChainedAuditLog
) -> SignedAuditAnchor:
    """Bit-flip on operator signature bytes (unfair; not key substitution)."""
    sig = bytearray(base64.b64decode(signed.signature_b64))
    sig[-1] ^= 0x01
    return SignedAuditAnchor(
        tip_hash=log.tip_hash(),
        entry_count=len(log._entries),
        signature_b64=base64.b64encode(bytes(sig)).decode("ascii"),
        public_key_b64=signed.public_key_b64,
    )


def _eval_attack(
    name: str,
    log: HashChainedAuditLog,
    *,
    anchor_tip: str,
    signed: SignedAuditAnchor,
    operator_public_key_b64: str,
    seed: int,
) -> dict[str, Any]:
    if name in OPERATOR_ATTACKS:
        outcomes = _operator_detectors(
            log,
            anchor_tip=anchor_tip,
            signed=signed,
            operator_public_key_b64=operator_public_key_b64,
        )
        return {
            "attack": name,
            "verify_passed": outcomes,
            "attack_detected": {k: not v for k, v in outcomes.items()},
        }
    if name == "adversary_rewrites_unsigned_anchor":
        operator = _operator_detectors(
            log,
            anchor_tip=anchor_tip,
            signed=signed,
            operator_public_key_b64=operator_public_key_b64,
        )
        adversary_tip = log.tip_hash()
        naive_unsigned_pass = verify_unsigned_anchor(log, anchor_tip=adversary_tip)
        return {
            "attack": name,
            "attack_detected": {
                "operator_unsigned_anchor": not operator["unsigned_anchor_tip"],
                "operator_signed_oob": not operator["signed_anchor_oob_key"],
                "adversary_supplied_unsigned_anchor": not naive_unsigned_pass,
            },
        }
    if name == "adversary_forge_signed_signature":
        operator = _operator_detectors(
            log,
            anchor_tip=anchor_tip,
            signed=signed,
            operator_public_key_b64=operator_public_key_b64,
        )
        forged = _forge_signed_anchor(signed, log)
        forged_oob = verify_signed_anchor(
            log, forged, operator_public_key_b64=operator_public_key_b64
        )
        return {
            "attack": name,
            "attack_detected": {
                "operator_unsigned_anchor": not operator["unsigned_anchor_tip"],
                "operator_signed_oob": not operator["signed_anchor_oob_key"],
                "bitflip_signed_oob": not forged_oob,
            },
            "note": "bitflip is not comparable to key substitution",
        }
    if name == "adversary_signed_key_substitution":
        attacker = AuditAnchorSigner.from_seed(seed + ATTACKER_KEY_OFFSET)
        attacker_anchor = attacker.sign_log(log)
        oob_detect = not verify_signed_anchor(
            log,
            attacker_anchor,
            operator_public_key_b64=operator_public_key_b64,
        )
        embedded_trust_pass = verify_signed_anchor(
            log,
            attacker_anchor,
            operator_public_key_b64=attacker_anchor.public_key_b64,
        )
        unsigned_operator = not verify_unsigned_anchor(log, anchor_tip=anchor_tip)
        unsigned_attacker = not verify_unsigned_anchor(
            log, anchor_tip=log.tip_hash()
        )
        return {
            "attack": name,
            "attack_detected": {
                "signed_operator_oob_key": oob_detect,
                "signed_trusting_embedded_key_in_anchor": not embedded_trust_pass,
                "unsigned_operator_tip": unsigned_operator,
                "unsigned_adversary_supplied_tip": unsigned_attacker,
            },
        }
    raise ValueError(name)


def run_matrix(seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    pristine = _build_log(rng)
    signer = AuditAnchorSigner.from_seed(seed)
    signed = signer.sign_log(pristine)
    anchor_tip = pristine.tip_hash()
    operator_pk = signer.operator_public_key_b64

    rows: list[dict[str, Any]] = []
    for attack in ATTACKS:
        log = copy.deepcopy(pristine)
        _apply_attack(attack, log, rng)
        rows.append(
            _eval_attack(
                attack,
                log,
                anchor_tip=anchor_tip,
                signed=signed,
                operator_public_key_b64=operator_pk,
                seed=seed,
            )
        )

    pristine_verify = verify_signed_anchor(
        pristine, signed, operator_public_key_b64=operator_pk
    )
    return {
        "seed": seed,
        "attacks": list(ATTACKS),
        "rows": rows,
        "operator_public_key_b64": operator_pk,
        "pristine_signed_verify_oob": pristine_verify,
    }


def _aggregate(
    rows_by_seed: dict[int, list[dict[str, Any]]],
    attack_names: tuple[str, ...],
) -> list[dict[str, Any]]:
    seeds = sorted(rows_by_seed)
    summary: list[dict[str, Any]] = []
    for attack in attack_names:
        row0 = next(r for r in rows_by_seed[seeds[0]] if r["attack"] == attack)
        keys = list(row0["attack_detected"].keys())
        counts = {k: 0 for k in keys}
        for seed in seeds:
            row = next(r for r in rows_by_seed[seed] if r["attack"] == attack)
            for key in keys:
                if row["attack_detected"][key]:
                    counts[key] += 1
        summary.append(
            {
                "attack": attack,
                "seeds": seeds,
                "detections": {k: f"{counts[k]}/{len(seeds)}" for k in keys},
            }
        )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit anchor attack harness")
    parser.add_argument("--seed", type=int, default=None, help="Single seed (legacy)")
    parser.add_argument(
        "--seeds",
        type=str,
        default="11,22,33",
        help="Comma-separated seeds for aggregation",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("/tmp/provable-agent-governance-eval"),
        help="Directory for JSON output (use eval/results/raw with --allow-repo-output)",
    )
    parser.add_argument(
        "--allow-repo-output",
        action="store_true",
        help="Allow writing under eval/results/raw/",
    )
    parser.add_argument(
        "--skip-env-record",
        action="store_true",
        help="Do not overwrite eval/results/environment.json",
    )
    args = parser.parse_args()
    if args.seed is not None:
        seeds = [args.seed]
    else:
        seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]

    record_environment(
        extra={"metric": "audit_anchor_attacks", "seeds": seeds},
        write=not args.skip_env_record,
    )
    per_seed = [run_matrix(s) for s in seeds]
    by_rows = {s: m["rows"] for s, m in zip(seeds, per_seed)}
    payload = {
        "metric_id": "audit_anchor_attacks",
        "seeds": seeds,
        "per_seed": per_seed,
        "operator_anchor_summary": _aggregate(by_rows, OPERATOR_ATTACKS),
        "adversary_summary": _aggregate(by_rows, ADVERSARY_ATTACKS),
        "pristine_control_signed_oob": sum(
            1 for m in per_seed if m["pristine_signed_verify_oob"]
        ),
    }
    out_path = write_external_result(
        args.output_dir,
        "audit_anchor_attacks.json",
        payload,
        allow_results_dir=args.allow_repo_output,
    )
    print(json.dumps({**payload, "written_to": str(out_path)}, indent=2))


if __name__ == "__main__":
    main()