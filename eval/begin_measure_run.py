#!/usr/bin/env python3
"""Start a unified measure run (sets MEASURE_RUN_ID and measure_run.json)."""

from __future__ import annotations

import sys

from common import begin_measure_run, git_dirty

if __name__ == "__main__":
    if git_dirty() and not __import__("os").environ.get("MEASURE_ALLOW_DIRTY"):
        print(
            "Refusing to start measure run on a dirty tree "
            "(commit first or set MEASURE_ALLOW_DIRTY=1)",
            file=sys.stderr,
        )
        sys.exit(1)
    rid = begin_measure_run()
    print(rid)