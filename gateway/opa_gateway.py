"""Thin OPA gateway in front of prototype tool semantics (M1/M4)."""

from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parent
_REPO = _ROOT.parent
_DEFAULT_POLICY = _ROOT / "policies" / "governance.rego"

sys.path.insert(0, str(_REPO / "prototype"))
from governance_stub import OrganisationState, Scope, mint_token  # noqa: E402


@dataclass
class GatewayState:
    org: OrganisationState = field(default_factory=OrganisationState)
    opa_bin: str = ""
    policy_path: Path = field(default_factory=lambda: _DEFAULT_POLICY)

    def __post_init__(self) -> None:
        if not self.opa_bin:
            self.opa_bin = os.environ.get("OPA_BIN", shutil.which("opa") or "")
        self.policy_path = Path(self.policy_path)


def opa_version(opa_bin: str) -> str:
    if not opa_bin or not Path(opa_bin).is_file():
        return "opa_not_found"
    try:
        return subprocess.check_output([opa_bin, "version"], text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return "opa_version_error"


def _scope_list(scopes: frozenset[Scope]) -> list[dict[str, str]]:
    return [{"tool": s.tool, "resource": s.resource} for s in scopes]


def _grant_payload(org: OrganisationState, grant_id: str) -> dict[str, Any] | None:
    g = org.grants.get(grant_id)
    if g is None:
        return None
    return {
        "id": g.grant_id,
        "subject": g.subject,
        "scopes": _scope_list(g.scopes),
        "revoked": g.revoked,
    }


def opa_allow(state: GatewayState, payload: dict[str, Any]) -> bool:
    if not state.opa_bin:
        raise RuntimeError("OPA binary not found; set OPA_BIN or install opa")
    cmd = [
        state.opa_bin,
        "eval",
        "--format",
        "raw",
        "-i",
        "/dev/stdin",
        "-d",
        str(state.policy_path),
        "data.governance.allow",
    ]
    out = subprocess.check_output(cmd, input=json.dumps(payload), text=True).strip()
    return out.lower() == "true"


def build_input(
    state: GatewayState,
    *,
    action: str,
    grant_id: str,
    actor: str = "",
    token_scopes: frozenset[Scope] | None = None,
    request: Scope | None = None,
    child_scopes: frozenset[Scope] | None = None,
) -> dict[str, Any]:
    sigma = "Halt" if state.org.halted else "Run"
    grant = _grant_payload(state.org, grant_id)
    inp: dict[str, Any] = {
        "action": action,
        "org": {"sigma": sigma},
        "grant": grant,
        "actor": actor,
        "token": {"scopes": _scope_list(token_scopes or frozenset())},
    }
    if request is not None:
        inp["request"] = {"tool": request.tool, "resource": request.resource}
    if child_scopes is not None:
        inp["delegate"] = {"child_scopes": _scope_list(child_scopes)}
    return inp


def gateway_invoke(state: GatewayState, grant_id: str, token_scopes: frozenset[Scope], req: Scope) -> bool:
    return opa_allow(
        state,
        build_input(state, action="invoke", grant_id=grant_id, token_scopes=token_scopes, request=req),
    )


def gateway_delegate(
    state: GatewayState, grant_id: str, parent_scopes: frozenset[Scope], child_scopes: frozenset[Scope]
) -> bool:
    return opa_allow(
        state,
        build_input(
            state,
            action="delegate",
            grant_id=grant_id,
            token_scopes=parent_scopes,
            child_scopes=child_scopes,
        ),
    )


def monotonic_ms() -> float:
    return time.perf_counter() * 1000.0