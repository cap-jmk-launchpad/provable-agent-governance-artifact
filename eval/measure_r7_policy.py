#!/usr/bin/env python3
"""R7: opa test on prototype/policy_examples/ plus Python reference check."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
POLICY_DIR = REPO / "prototype" / "policy_examples"
GATEWAY_OPA = REPO / "gateway" / ".bin" / "opa"
RAW = REPO / "eval" / "results" / "raw"

sys.path.insert(0, str(REPO / "prototype"))
from policy_examples.grant_policy_reference import deploy_agent  # noqa: E402


def resolve_opa() -> str:
    env = os.environ.get("OPA_BIN", "").strip()
    if env and Path(env).is_file():
        return env
    if GATEWAY_OPA.is_file():
        return str(GATEWAY_OPA)
    which = shutil.which("opa")
    if which:
        return which
    raise FileNotFoundError("OPA binary not found; run make gateway-run once or set OPA_BIN")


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
        "stdout": proc.stdout,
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
    out.pop("stdout", None)
    return out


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
    py_block = python_reference_check()
    opa_block = _rel_paths(opa_block)
    try:
        opa_rel = str(Path(opa).resolve().relative_to(REPO.resolve()))
    except ValueError:
        opa_rel = Path(opa).name
    payload = {
        "metric": "R7",
        "opa_bin": opa_rel,
        "policy_dir": str(POLICY_DIR.relative_to(REPO)),
        "opa_test": opa_block,
        "python_reference": py_block,
        "summary": {
            "opa_tests_passed": opa_block.get("tests_passed", 0),
            "opa_tests_failed": opa_block.get("tests_failed", 0),
            "pass": opa_block.get("pass", False) and py_block["pass"],
        },
    }
    RAW.mkdir(parents=True, exist_ok=True)
    out_path = RAW / "r7_policy_check.json"
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")
    if not payload["summary"]["pass"]:
        sys.exit(1)


if __name__ == "__main__":
    main()