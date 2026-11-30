"""Shared utilities for M1–M5 measurements."""

from __future__ import annotations

import json
import math
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = REPO_ROOT / "eval" / "results" / "raw"
ENV_FILE = REPO_ROOT / "eval" / "results" / "environment.json"
DEFAULT_SEEDS = (11, 22, 33)
TRIALS_M1_M2 = 30
TRIALS_M4 = 100


def repo_git_sha() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True
        )
        return out.strip()
    except subprocess.CalledProcessError:
        return "unknown"


def librebase_clone_note() -> dict[str, str]:
    """Record whether OSS Librebase exposes governance APIs (spot-check, no secrets)."""
    return {
        "repository": "https://github.com/librebase-official/librebase",
        "governance_grant_api": "not_present_in_oss_tree",
        "measurement_backend": "prototype.governance_stub",
        "rationale": (
            "OSS Librebase is lidb/Studio/MCP; agent grant/OBO/halt from the paper "
            "are exercised on the documented faithful mock pending product integration."
        ),
    }


def record_environment(*, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    env = {
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version,
        "platform": platform.platform(),
        "repo_sha": repo_git_sha(),
        "default_seeds": list(DEFAULT_SEEDS),
        "librebase": librebase_clone_note(),
    }
    if extra:
        env.update(extra)
    ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    ENV_FILE.write_text(json.dumps(env, indent=2) + "\n", encoding="utf-8")
    return env


def write_result(metric_id: str, payload: dict[str, Any]) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"{metric_id}.json"
    payload = {**payload, "metric_id": metric_id, "written_at": datetime.now(timezone.utc).isoformat()}
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def assert_output_outside_repo(output_dir: Path) -> Path:
    """Harness results must not live inside the git checkout."""
    resolved = output_dir.expanduser().resolve()
    repo = REPO_ROOT.resolve()
    if resolved == repo or repo in resolved.parents:
        raise ValueError(
            f"output-dir must be outside the repository (got {resolved}, repo {repo})"
        )
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def write_external_result(
    output_dir: Path, filename: str, payload: dict[str, Any]
) -> Path:
    path = assert_output_outside_repo(output_dir) / filename
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def mean_std(values: Iterable[float]) -> tuple[float, float, int]:
    xs = list(values)
    n = len(xs)
    if n == 0:
        return 0.0, 0.0, 0
    mu = sum(xs) / n
    if n == 1:
        return mu, 0.0, n
    var = sum((x - mu) ** 2 for x in xs) / (n - 1)
    return mu, math.sqrt(var), n


def percentile(sorted_vals: list[float], p: float) -> float:
    if not sorted_vals:
        return 0.0
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def monotonic_ms() -> float:
    return time.perf_counter() * 1000.0