"""Shared utilities for M1–M5 measurements."""

from __future__ import annotations

import json
import math
import os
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
GATEWAY_ENV_FILE = REPO_ROOT / "gateway" / "results" / "raw" / "environment.json"
RUN_META_FILE = REPO_ROOT / "eval" / "results" / "measure_run.json"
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


def git_dirty() -> bool:
    try:
        out = subprocess.check_output(
            ["git", "status", "--porcelain"], cwd=REPO_ROOT, text=True
        )
        return bool(out.strip())
    except subprocess.CalledProcessError:
        return False


def linux_kernel_release() -> str:
    return platform.release()


def substrate_spot_check() -> dict[str, str]:
    """Record that M1--M5 use only the in-repo generic reference (no product deployment)."""
    return {
        "measurement_backend": "prototype.governance_stub",
        "gateway_backend": "gateway.measure_gateway (OPA 1.0.0)",
        "external_product_traces": "none",
        "rationale": (
            "All reported metrics come from the generic control-plane stub, "
            "audit-viewer replay mock, and OPA gateway in this repository."
        ),
    }


def cpu_core_count() -> int | None:
    try:
        cpuinfo = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
        return sum(1 for line in cpuinfo.splitlines() if line.startswith("processor"))
    except OSError:
        return None


def cpu_model_name() -> str:
    try:
        cpuinfo = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
        for line in cpuinfo.splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    name = platform.processor()
    return name if name else "unknown"


def memory_gib() -> float | None:
    try:
        meminfo = Path("/proc/meminfo").read_text(encoding="utf-8", errors="replace")
        for line in meminfo.splitlines():
            if line.startswith("MemTotal:"):
                kib = int(line.split()[1])
                return round(kib / (1024 * 1024), 2)
    except (OSError, ValueError):
        return None
    return None


def begin_measure_run() -> str:
    """Idempotent start of a unified measurement run."""
    run_id = os.environ.get("MEASURE_RUN_ID", "").strip()
    if not run_id:
        sha = repo_git_sha()
        short = sha[:12] if sha != "unknown" else "unknown"
        run_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{short}"
        os.environ["MEASURE_RUN_ID"] = run_id
    meta = {
        "run_id": run_id,
        "started_at": datetime.now(timezone.utc).isoformat(),
        "repo_sha": repo_git_sha(),
        "git_dirty": git_dirty(),
        "default_seeds": list(DEFAULT_SEEDS),
    }
    RUN_META_FILE.parent.mkdir(parents=True, exist_ok=True)
    RUN_META_FILE.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return run_id


def measure_run_context() -> dict[str, Any]:
    if RUN_META_FILE.is_file():
        return json.loads(RUN_META_FILE.read_text(encoding="utf-8"))
    return {
        "run_id": os.environ.get("MEASURE_RUN_ID", "unknown"),
        "repo_sha": repo_git_sha(),
        "git_dirty": git_dirty(),
    }


def build_environment_record(*, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    ctx = measure_run_context()
    mem = memory_gib()
    env = {
        "run_id": ctx.get("run_id", "unknown"),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version.split()[0],
        "python_version_full": sys.version,
        "platform": platform.platform(),
        "linux_kernel": linux_kernel_release(),
        "cpu_model": cpu_model_name(),
        "cpu_cores": cpu_core_count(),
        "memory_gib": mem,
        "repo_sha": ctx.get("repo_sha", repo_git_sha()),
        "git_dirty": ctx.get("git_dirty", git_dirty()),
        "default_seeds": list(DEFAULT_SEEDS),
        "substrate_spot_check": substrate_spot_check(),
    }
    if extra:
        env.update(extra)
    return env


def _gateway_finalize_extra() -> dict[str, Any]:
    """OPA gateway metadata for environment.json (written at run finalize)."""
    extra: dict[str, Any] = {
        "metric": "gateway_m1_m4",
        "policy": "gateway/policies/governance.rego",
    }
    opa = REPO_ROOT / "gateway" / ".bin" / "opa"
    if opa.is_file():
        extra["opa_bin"] = "gateway/.bin/opa"
        try:
            out = subprocess.check_output(
                [str(opa), "version"], cwd=REPO_ROOT, text=True, stderr=subprocess.STDOUT
            )
            extra["opa_version"] = out.strip()
        except (subprocess.CalledProcessError, OSError):
            extra["opa_version"] = "unknown"
    else:
        extra["opa_bin"] = "gateway/.bin/opa (missing at finalize)"
    return extra


def finalize_measure_environment(*, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    env = build_environment_record(extra=extra)
    ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    ENV_FILE.write_text(json.dumps(env, indent=2) + "\n", encoding="utf-8")
    gw_env = build_environment_record(extra=_gateway_finalize_extra())
    GATEWAY_ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    GATEWAY_ENV_FILE.write_text(json.dumps(gw_env, indent=2) + "\n", encoding="utf-8")
    ctx = measure_run_context()
    ctx["finalized_at"] = env["recorded_at"]
    RUN_META_FILE.write_text(json.dumps(ctx, indent=2) + "\n", encoding="utf-8")
    return env


def record_environment(
    *, extra: dict[str, Any] | None = None, write: bool = True
) -> dict[str, Any]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    env = build_environment_record(extra=extra)
    if write:
        ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
        ENV_FILE.write_text(json.dumps(env, indent=2) + "\n", encoding="utf-8")
    return env


def write_result(metric_id: str, payload: dict[str, Any]) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / f"{metric_id}.json"
    ctx = measure_run_context()
    payload = {
        **payload,
        "metric_id": metric_id,
        "run_id": ctx.get("run_id", "unknown"),
        "repo_sha": ctx.get("repo_sha", repo_git_sha()),
        "git_dirty": ctx.get("git_dirty", git_dirty()),
        "written_at": datetime.now(timezone.utc).isoformat(),
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def assert_output_outside_repo(output_dir: Path, *, allow_results_dir: bool = False) -> Path:
    """Harness results must not live inside the git checkout unless allow_results_dir."""
    resolved = output_dir.expanduser().resolve()
    repo = REPO_ROOT.resolve()
    results = RESULTS_DIR.resolve()
    if allow_results_dir and resolved == results:
        results.mkdir(parents=True, exist_ok=True)
        return results
    if resolved == repo or repo in resolved.parents:
        raise ValueError(
            f"output-dir must be outside the repository (got {resolved}, repo {repo})"
        )
    resolved.mkdir(parents=True, exist_ok=True)
    return resolved


def write_external_result(
    output_dir: Path,
    filename: str,
    payload: dict[str, Any],
    *,
    allow_results_dir: bool = False,
) -> Path:
    path = assert_output_outside_repo(output_dir, allow_results_dir=allow_results_dir) / filename
    ctx = measure_run_context()
    payload = {
        **payload,
        "run_id": ctx.get("run_id", "unknown"),
        "repo_sha": ctx.get("repo_sha", repo_git_sha()),
        "git_dirty": ctx.get("git_dirty", git_dirty()),
        "written_at": datetime.now(timezone.utc).isoformat(),
    }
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