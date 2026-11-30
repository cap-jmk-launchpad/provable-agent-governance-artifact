"""In-flight tool simulation for halt latency (M2)."""

from __future__ import annotations

import threading
import time

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO / "prototype"))
from governance_stub import OrganisationState, Scope, mint_token  # noqa: E402


def run_inflight_until_halt(
    org: OrganisationState,
    *,
    grant_id: str,
    agent: str,
    poll_interval_s: float = 0.05,
    max_duration_s: float = 30.0,
) -> dict[str, float | bool]:
    """Returns halt_to_reject_s and whether reject occurred within max_duration."""
    stop = threading.Event()
    halt_at: list[float] = []
    reject_at: list[float] = []
    outcome: dict[str, float | bool] = {
        "reject_observed": False,
        "halt_to_reject_s": max_duration_s,
    }

    def worker() -> None:
        while not stop.is_set():
            try:
                mint_token(org, grant_id, agent)
            except PermissionError:
                reject_at.append(time.perf_counter())
                outcome["reject_observed"] = True
                stop.set()
                return
            time.sleep(poll_interval_s)

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    time.sleep(0.2)
    halt_at.append(time.perf_counter())
    org.halt()
    deadline = halt_at[0] + max_duration_s
    while time.perf_counter() < deadline and not outcome["reject_observed"]:
        time.sleep(0.01)
    stop.set()
    t.join(timeout=1.0)
    if outcome["reject_observed"] and reject_at:
        outcome["halt_to_reject_s"] = reject_at[0] - halt_at[0]
    return outcome


def setup_org_with_grant(grant_id: str = "g1", agent: str = "agent-a") -> OrganisationState:
    org = OrganisationState()
    scopes = frozenset({Scope("read", "mail")})
    org.grants.create_grant(grant_id, agent, scopes, ttl_seconds=3600)
    mint_token(org, grant_id, agent)
    return org