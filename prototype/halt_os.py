"""OS-level agent termination for halt drills (SIGTERM then SIGKILL)."""

from __future__ import annotations

import os
import signal
import time
from pathlib import Path
from typing import Literal

Outcome = Literal["terminated_grace", "terminated_force", "already_dead", "failed"]


def _proc_state(pid: int) -> str | None:
    try:
        for line in Path(f"/proc/{pid}/status").read_text(encoding="utf-8").splitlines():
            if line.startswith("State:"):
                return line.split()[1]
    except (FileNotFoundError, PermissionError, OSError):
        return None
    return None


def _process_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    state = _proc_state(pid)
    if state == "Z":
        return False
    return True


def halt_agent_process(
    pid: int,
    *,
    grace_s: float = 0.5,
    poll_s: float = 0.01,
    force_timeout_s: float = 5.0,
) -> dict[str, float | str | bool]:
    """
  Reference halt path: authorization halt at the control plane plus OS escalation.

  Sends SIGTERM, waits up to grace_s, then SIGKILL if the process is still alive.
  """
    started = time.perf_counter()

    outcome: Outcome = "failed"
    if not _process_running(pid):
        return {
            "outcome": "already_dead",
            "terminated": True,
            "latency_s": 0.0,
            "sigterm_sent": False,
            "sigkill_sent": False,
        }

    sigterm_sent = False
    try:
        os.kill(pid, signal.SIGTERM)
        sigterm_sent = True
    except ProcessLookupError:
        return {
            "outcome": "already_dead",
            "terminated": True,
            "latency_s": time.perf_counter() - started,
            "sigterm_sent": False,
            "sigkill_sent": False,
        }

    grace_deadline = time.perf_counter() + grace_s
    while time.perf_counter() < grace_deadline:
        if not _process_running(pid):
            outcome = "terminated_grace"
            return {
                "outcome": outcome,
                "terminated": True,
                "latency_s": time.perf_counter() - started,
                "sigterm_sent": sigterm_sent,
                "sigkill_sent": False,
            }
        time.sleep(poll_s)

    sigkill_sent = False
    if _process_running(pid):
        try:
            os.kill(pid, signal.SIGKILL)
            sigkill_sent = True
        except ProcessLookupError:
            return {
                "outcome": "already_dead",
                "terminated": True,
                "latency_s": time.perf_counter() - started,
                "sigterm_sent": sigterm_sent,
                "sigkill_sent": False,
            }

        force_deadline = time.perf_counter() + force_timeout_s
        while time.perf_counter() < force_deadline:
            if not _process_running(pid):
                outcome = "terminated_force"
                return {
                    "outcome": outcome,
                    "terminated": True,
                    "latency_s": time.perf_counter() - started,
                    "sigterm_sent": sigterm_sent,
                    "sigkill_sent": sigkill_sent,
                }
            time.sleep(poll_s)

    return {
        "outcome": "failed",
        "terminated": not _process_running(pid),
        "latency_s": time.perf_counter() - started,
        "sigterm_sent": sigterm_sent,
        "sigkill_sent": sigkill_sent,
    }