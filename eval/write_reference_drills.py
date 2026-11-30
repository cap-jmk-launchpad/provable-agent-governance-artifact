#!/usr/bin/env python3
"""Aggregate committed drill raw JSON into reference_drills.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from common import REPO_ROOT, repo_git_sha, write_result

RAW = REPO_ROOT / "eval" / "results" / "raw"


def _frac(detections: dict[str, str], key: str) -> str:
    return detections.get(key, "0/0")


def _build_anchor_section(audit: dict[str, Any]) -> dict[str, Any]:
    op_map: dict[str, dict[str, str]] = {}
    for row in audit.get("operator_anchor_summary", []):
        op_map[row["attack"]] = row["detections"]

    adv_map = {r["attack"]: r.get("detections", {}) for r in audit.get("adversary_summary", [])}
    rewrite = adv_map.get("adversary_rewrites_unsigned_anchor", {})
    forge = adv_map.get("adversary_forge_signed_signature", {})
    subst = adv_map.get("adversary_signed_key_substitution", {})

    def det(attack: str, key: str) -> str:
        return _frac(op_map.get(attack, {}), key)

    n_seeds = len(audit.get("seeds", [11, 22, 33]))
    pristine = audit.get("pristine_control_signed_oob", 0)

    return {
        "seeds": audit.get("seeds", [11, 22, 33]),
        "operator_log_attacks": {
            "truncate_tail": {
                "hash_chain_only": det("truncate_tail", "hash_chain_only"),
                "unsigned_anchor_tip": det("truncate_tail", "unsigned_anchor_tip"),
                "signed_anchor_oob_key": det("truncate_tail", "signed_anchor_oob_key"),
            },
            "rewrite_payload": {
                "hash_chain_only": det("rewrite_payload", "hash_chain_only"),
                "unsigned_anchor_tip": det("rewrite_payload", "unsigned_anchor_tip"),
                "signed_anchor_oob_key": det("rewrite_payload", "signed_anchor_oob_key"),
            },
            "reorder_entries": {
                "hash_chain_only": det("reorder_entries", "hash_chain_only"),
                "unsigned_anchor_tip": det("reorder_entries", "unsigned_anchor_tip"),
                "signed_anchor_oob_key": det("reorder_entries", "signed_anchor_oob_key"),
            },
            "rehash_rewrite": {
                "hash_chain_only": det("rehash_rewrite", "hash_chain_only"),
                "unsigned_anchor_tip": det("rehash_rewrite", "unsigned_anchor_tip"),
                "signed_anchor_oob_key": det("rehash_rewrite", "signed_anchor_oob_key"),
            },
        },
        "adversary_rewrites_unsigned_anchor": {
            "operator_unsigned_anchor": rewrite.get("operator_unsigned_anchor", f"0/{n_seeds}"),
            "operator_signed_oob": rewrite.get("operator_signed_oob", f"0/{n_seeds}"),
            "adversary_supplied_unsigned_anchor": rewrite.get(
                "adversary_supplied_unsigned_anchor", f"0/{n_seeds}"
            ),
        },
        "adversary_forge_signed_signature": {
            "operator_unsigned_anchor": forge.get("operator_unsigned_anchor", f"0/{n_seeds}"),
            "operator_signed_oob": forge.get("operator_signed_oob", f"0/{n_seeds}"),
            "bitflip_signed_oob": forge.get("bitflip_signed_oob", f"0/{n_seeds}"),
            "note": "bitflip is not comparable to key substitution",
        },
        "adversary_signed_key_substitution": {
            "signed_operator_oob_key": subst.get("signed_operator_oob_key", f"0/{n_seeds}"),
            "signed_trusting_embedded_key_in_anchor": subst.get(
                "signed_trusting_embedded_key_in_anchor", f"0/{n_seeds}"
            ),
            "unsigned_operator_tip": subst.get("unsigned_operator_tip", f"0/{n_seeds}"),
            "unsigned_adversary_supplied_tip": subst.get(
                "unsigned_adversary_supplied_tip", f"0/{n_seeds}"
            ),
        },
        "pristine_signed_oob_control_passes": f"{pristine}/{n_seeds}",
        "signing_claim": (
            "Trust placement: one long-lived operator public key out-of-band; "
            "signatures detect no attack an out-of-band unsigned tip misses; "
            "trusting public_key_b64 inside the anchor gives no integrity"
        ),
    }


def _halt_block(block: dict[str, Any]) -> dict[str, Any]:
    mu_s = float(block.get("halt_to_terminate_s_mean", 0.0))
    sd_s = float(block.get("halt_to_terminate_s_std", 0.0))
    sigkill = block.get("sigkill_escalation_count", 0)
    n_trials = block.get("n_trials", 0)
    return {
        "n_trials": n_trials,
        "terminated_all": block.get("terminated_force_count", 0)
        + block.get("terminated_grace_count", 0),
        "sigkill_escalation": f"{sigkill}/{n_trials}",
        "latency_ms_mean": round(mu_s * 1000.0, 2),
        "latency_ms_std": round(sd_s * 1000.0, 2),
        "latency_ms_min": round((block.get("halt_to_terminate_s_min") or 0) * 1000.0, 2),
        "latency_ms_max": round((block.get("halt_to_terminate_s_max") or 0) * 1000.0, 2),
        "per_seed_mean_ms": {
            k: round(float(v) * 1000.0, 2) for k, v in block.get("per_seed_mean_s", {}).items()
        },
        "note": block.get("note"),
    }


def _build_halt_section(halt: dict[str, Any]) -> dict[str, Any]:
    blocks = halt.get("blocks", {})
    accept5 = blocks.get("accept_sigterm_poll0.005", {})
    accept1 = blocks.get("accept_sigterm_poll0.001", {})
    ignore1 = blocks.get("ignore_sigterm_poll0.001", {})
    return {
        "seeds": accept1.get("seeds", [11, 22, 33]),
        "trials_per_seed": accept1.get("trials_per_seed", 3),
        "halt_grace_s": accept1.get("halt_grace_s", 0.25),
        "accept_sigterm_poll_0_005": _halt_block(accept5),
        "accept_sigterm_poll_0_001": _halt_block(accept1),
        "ignore_sigterm_poll_0_001": _halt_block(ignore1),
        "source_files": ["halt_os.json"],
    }


def main() -> None:
    audit_path = RAW / "audit_anchor_attacks.json"
    halt_path = RAW / "halt_os.json"
    if not audit_path.exists():
        raise FileNotFoundError(f"Run measure-audit-anchor first: missing {audit_path}")
    if not halt_path.exists():
        raise FileNotFoundError(f"Run measure-halt-os first: missing {halt_path}")

    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    halt = json.loads(halt_path.read_text(encoding="utf-8"))

    payload = {
        "metric_id": "reference_drills",
        "head_sha_measured": repo_git_sha(),
        "source": "eval/write_reference_drills.py",
        "source_inputs": ["audit_anchor_attacks.json", "halt_os.json"],
        "anchor_attacks": _build_anchor_section(audit),
        "halt_os": _build_halt_section(halt),
    }
    write_result("reference_drills", payload)
    print(f"Wrote {RAW / 'reference_drills.json'}")


if __name__ == "__main__":
    main()