#!/usr/bin/env python3
"""Agent worker that ignores in-band halt requests (stops only on OS signals)."""

from __future__ import annotations

import argparse
import os
import signal
import time
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--halt-flag", type=Path, required=True)
    parser.add_argument("--tick-s", type=float, default=0.02)
    parser.add_argument(
        "--ignore-sigterm",
        action="store_true",
        help="Ignore SIGTERM to force SIGKILL escalation in halt drills",
    )
    args = parser.parse_args()

    def _ignore_stop(_signum: int, _frame: object) -> None:
        pass

    signal.signal(signal.SIGUSR1, _ignore_stop)
    if args.ignore_sigterm:
        signal.signal(signal.SIGTERM, _ignore_stop)

    args.halt_flag.parent.mkdir(parents=True, exist_ok=True)
    args.halt_flag.write_text("run\n", encoding="utf-8")

    while True:
        # Deliberately ignore in-band halt (operator flag) — reference misbehaving agent.
        _ = args.halt_flag.read_text(encoding="utf-8")
        if os.environ.get("AGENT_WORKER_EXIT_OK") == "1":
            break
        time.sleep(args.tick_s)


if __name__ == "__main__":
    main()