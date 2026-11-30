#!/usr/bin/env python3
"""Regenerate macros and fail if eval-macros.tex would change."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MACROS = REPO / "paper" / "generated" / "eval-macros.tex"


def main() -> int:
    before = MACROS.read_text(encoding="utf-8") if MACROS.exists() else None
    subprocess.check_call([sys.executable, str(REPO / "eval" / "generate_macros.py")])
    after = MACROS.read_text(encoding="utf-8")
    if before is not None and before != after:
        print("DRIFT: paper/generated/eval-macros.tex out of sync with raw JSON", file=sys.stderr)
        return 1
    print("OK: macros match raw results")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())