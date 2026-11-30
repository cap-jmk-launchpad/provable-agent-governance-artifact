"""Merge M1/M4 metric pass flags with positive and deny-all controls."""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RAW = REPO / "eval" / "results" / "raw"


def _load(name: str) -> dict:
    return json.loads((RAW / f"{name}.json").read_text(encoding="utf-8"))


def _save(name: str, data: dict) -> None:
    (RAW / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _combined(metric_pass: bool, pos: dict, deny: dict) -> bool:
    return (
        bool(metric_pass)
        and pos["summary"]["pass"]
        and float(pos["summary"]["allow_rate_mean"]) >= 1.0 - 1e-9
        and deny["summary"]["pass"]
        and float(deny["summary"]["allow_rate_mean"]) <= 1e-9
    )


def patch_stub_m1_m4() -> None:
    """Requires m1_revocation, m4_delegation, and positive control JSON on disk."""
    m1_pos, m1_deny = _load("m1_positive"), _load("m1_deny_all")
    m4_pos, m4_deny = _load("m4_positive"), _load("m4_deny_all")

    m1 = _load("m1_revocation")
    m1["summary"]["pass_metric_only"] = m1["summary"]["pass"]
    m1["summary"]["pass"] = _combined(m1["summary"]["pass_metric_only"], m1_pos, m1_deny)
    _save("m1_revocation", m1)

    m4 = _load("m4_delegation")
    m4["summary"]["pass_metric_only"] = m4["summary"]["pass"]
    m4["summary"]["pass"] = _combined(m4["summary"]["pass_metric_only"], m4_pos, m4_deny)
    _save("m4_delegation", m4)