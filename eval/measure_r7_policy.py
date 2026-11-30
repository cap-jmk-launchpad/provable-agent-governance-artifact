#!/usr/bin/env python3
"""R7: opa test, exhaustive 4x4 containment, mutant rejection, Python reference."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
POLICY_DIR = REPO / "prototype" / "policy_examples"
MUTANT_POLICY = POLICY_DIR / "grant_deploy_over.rego"
GATEWAY_OPA = REPO / "gateway" / ".bin" / "opa"
RAW = REPO / "eval" / "results" / "raw"
GRANT_PAIRS = frozenset({(0, 0)})
DOMAIN = range(4)

sys.path.insert(0, str(REPO / "prototype"))
from policy_examples.grant_policy_reference import deploy_agent  # noqa: E402

sys.path.insert(0, str(REPO / "eval"))
from common import DEFAULT_SEEDS, mean_std, measure_run_context, repo_git_sha  # noqa: E402


def resolve_opa() -> str:
    env = os.environ.get("OPA_BIN", "").strip()
    if env and Path(env).is_file():
        return env
    rel = REPO / "gateway" / ".bin" / "opa"
    if rel.is_file():
        return str(rel)
    if GATEWAY_OPA.is_file():
        return str(GATEWAY_OPA)
    which = shutil.which("opa")
    if which:
        return which
    raise FileNotFoundError("OPA binary not found; run make gateway-run once or set OPA_BIN")


def opa_version(opa: str) -> str:
    proc = subprocess.run([opa, "version"], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return proc.stdout.strip() or proc.stderr.strip() or "unknown"
    return proc.stdout.strip().splitlines()[0] if proc.stdout else "unknown"


def _rel_paths(obj: object) -> object:
    prefix = str(REPO.resolve())
    if isinstance(obj, dict):
        return {k: _rel_paths(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_rel_paths(v) for v in obj]
    if isinstance(obj, str) and obj.startswith(prefix):
        return str(Path(obj).relative_to(REPO))
    if isinstance(obj, str) and obj.startswith(prefix + "/"):
        return obj[len(prefix) + 1 :]
    return obj


def run_opa_test(opa: str) -> dict:
    proc = subprocess.run(
        [opa, "test", str(POLICY_DIR), "-v", "--format", "json"],
        capture_output=True,
        text=True,
        check=False,
    )
    out: dict = {
        "exit_code": proc.returncode,
        "stderr": proc.stderr,
    }
    try:
        parsed = json.loads(proc.stdout) if proc.stdout.strip() else []
    except json.JSONDecodeError:
        parsed = []
    if isinstance(parsed, list):
        failed = sum(1 for row in parsed if row.get("fail") is True)
        passed = len(parsed) - failed
        out["results"] = [
            {"name": row.get("name"), "package": row.get("package"), "fail": row.get("fail", False)}
            for row in parsed
        ]
        out["tests_passed"] = passed
        out["tests_failed"] = failed
        out["pass"] = proc.returncode == 0 and failed == 0 and passed > 0
    else:
        out["tests_passed"] = 0
        out["tests_failed"] = 0
        out["pass"] = proc.returncode == 0
    return out


def eval_allow(opa: str, package: str, tool: int, resource: int) -> bool | None:
    query = f"data.{package}.allow"
    inp = json.dumps({"tool": tool, "resource": resource})
    policy = MUTANT_POLICY if package == "grant_deploy_over" else POLICY_DIR / "grant_deploy.rego"
    proc = subprocess.run(
        [opa, "eval", query, "-d", str(policy), "--stdin-input", "--format", "raw"],
        input=inp,
        capture_output=True,
        text=True,
        check=False,
    )
    raw = proc.stdout.strip().lower()
    if proc.returncode != 0:
        return None
    if raw in ("true", "1"):
        return True
    if raw in ("false", "0", ""):
        return False
    return None


def exhaustive_containment(opa: str, package: str, *, grant: frozenset[tuple[int, int]]) -> dict:
    cases: list[dict] = []
    mismatches = 0
    for tool in DOMAIN:
        for resource in DOMAIN:
            expected = (tool, resource) in grant
            observed = eval_allow(opa, package, tool, resource)
            ok = observed is not None and observed == expected
            if not ok:
                mismatches += 1
            cases.append(
                {
                    "tool": tool,
                    "resource": resource,
                    "expected_allow": expected,
                    "observed_allow": observed,
                    "pass": ok,
                }
            )
    return {
        "package": package,
        "domain_size": len(cases),
        "mismatches": mismatches,
        "pass": mismatches == 0 and len(cases) == 16,
        "cases": cases,
    }


def time_exhaustive_runs(opa: str, seed: int) -> float:
    _ = seed
    t0 = time.perf_counter()
    exhaustive_containment(opa, "grant_deploy", grant=GRANT_PAIRS)
    return (time.perf_counter() - t0) * 1000.0


def python_reference_check() -> dict:
    ok_in = deploy_agent(0, 0) == 0
    out_fail = False
    try:
        deploy_agent(1, 0)
    except PermissionError:
        out_fail = True
    return {
        "in_grant_ok": ok_in,
        "out_of_grant_rejected": out_fail,
        "pass": ok_in and out_fail,
    }


def main() -> None:
    opa = resolve_opa()
    opa_block = run_opa_test(opa)
    opa_block = _rel_paths(opa_block)
    good = exhaustive_containment(opa, "grant_deploy", grant=GRANT_PAIRS)
    mutant = exhaustive_containment(opa, "grant_deploy_over", grant=GRANT_PAIRS)
    mutant_rejected = not mutant["pass"] and mutant["mismatches"] > 0

    timing_ms: list[float] = []
    for seed in DEFAULT_SEEDS:
        timing_ms.append(time_exhaustive_runs(opa, seed))
    mu_t, sd_t, _ = mean_std(timing_ms)
    per_seed_ms = {str(s): timing_ms[i] for i, s in enumerate(DEFAULT_SEEDS)}

    py_block = python_reference_check()
    try:
        opa_rel = str(Path(opa).resolve().relative_to(REPO.resolve()))
    except ValueError:
        opa_rel = Path(opa).name

    summary_pass = (
        opa_block.get("pass", False)
        and py_block["pass"]
        and good["pass"]
        and mutant_rejected
    )
    ctx = measure_run_context()
    payload = {
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "run_id": ctx.get("run_id", "unknown"),
        "repo_sha": ctx.get("repo_sha", repo_git_sha()),
        "git_dirty": ctx.get("git_dirty", False),
        "opa_version": opa_version(opa),
        "metric": "R7",
        "opa_bin": opa_rel,
        "policy_dir": str(POLICY_DIR.relative_to(REPO)),
        "grant_pairs": [{"tool": t, "resource": r} for t, r in sorted(GRANT_PAIRS)],
        "opa_test": opa_block,
        "exhaustive_containment": good,
        "mutant_over_grant": {
            "policy": str(MUTANT_POLICY.relative_to(REPO)),
            "containment": mutant,
            "rejected_by_check": mutant_rejected,
        },
        "exhaustive_timing_ms": {
            "per_seed": per_seed_ms,
            "mean": mu_t,
            "std": sd_t,
            "seeds": list(DEFAULT_SEEDS),
        },
        "python_reference": py_block,
        "summary": {
            "opa_tests_passed": opa_block.get("tests_passed", 0),
            "opa_tests_failed": opa_block.get("tests_failed", 0),
            "exhaustive_pass": good["pass"],
            "mutant_rejected": mutant_rejected,
            "pass": summary_pass,
        },
    }
    RAW.mkdir(parents=True, exist_ok=True)
    out_path = RAW / "r7_policy_check.json"
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")
    if not summary_pass:
        sys.exit(1)


if __name__ == "__main__":
    main()