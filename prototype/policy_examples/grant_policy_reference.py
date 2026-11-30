"""Reference semantics for R7 deploy grant containment (Python, mirrors Rego policy)."""

from __future__ import annotations

GRANT_SCOPES = frozenset({(0, 0)})


def grant_contains(tool: int, resource: int) -> bool:
    return (tool, resource) in GRANT_SCOPES


def policy_allow(tool: int, resource: int) -> bool:
    if not grant_contains(tool, resource):
        raise PermissionError("policy exceeds grant")
    return True


def deploy_agent(req_tool: int, req_resource: int) -> int:
    if not grant_contains(req_tool, req_resource):
        raise PermissionError("deploy exceeds grant")
    policy_allow(req_tool, req_resource)
    return 0