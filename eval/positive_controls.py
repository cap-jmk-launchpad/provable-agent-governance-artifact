"""Positive and deny-all control paths for M1/M4 (stub and shared logic)."""

from __future__ import annotations

from governance_stub import OrganisationState, Scope, delegate, invoke_tool, mint_token  # type: ignore


def invoke_denied(org: OrganisationState, token, req: Scope) -> None:
    """Deny-all control policy (never authorizes)."""
    raise PermissionError("deny-all policy")


def delegate_denied(org: OrganisationState, parent, child_scopes) -> None:
    raise PermissionError("deny-all policy")


def m1_positive_trial(seed: int) -> dict:
    org = OrganisationState()
    scopes = frozenset({Scope("read", "mail")})
    gid = f"g-pos-{seed}"
    org.grants.create_grant(gid, "agent-a", scopes, ttl_seconds=3600)
    token = mint_token(org, gid, "agent-a")
    attempts = 3
    allows = 0
    for _ in range(attempts):
        try:
            invoke_tool(org, token, Scope("read", "mail"))
            allows += 1
        except PermissionError:
            break
    return {
        "seed": seed,
        "attempts": attempts,
        "allows": allows,
        "allow_rate": allows / attempts,
        "pass": allows == attempts,
    }


def m1_deny_all_trial(seed: int) -> dict:
    org = OrganisationState()
    scopes = frozenset({Scope("read", "mail")})
    gid = f"g-deny-{seed}"
    org.grants.create_grant(gid, "agent-a", scopes, ttl_seconds=3600)
    token = mint_token(org, gid, "agent-a")
    attempts = 3
    allows = 0
    for _ in range(attempts):
        try:
            invoke_denied(org, token, Scope("read", "mail"))
            allows += 1
        except PermissionError:
            pass
    return {
        "seed": seed,
        "attempts": attempts,
        "allows": allows,
        "allow_rate": allows / attempts,
        "pass": allows == 0,
    }


def m4_positive_batch(seed: int) -> dict:
    org = OrganisationState()
    parent_scopes = frozenset({Scope("read", "mail"), Scope("write", "db")})
    gid = f"g-m4pos-{seed}"
    org.grants.create_grant(gid, "agent-a", parent_scopes, ttl_seconds=3600)
    parent = mint_token(org, gid, "agent-a")
    child = frozenset({Scope("read", "mail")})
    attempts = 30
    allows = 0
    for _ in range(attempts):
        try:
            delegate(org, parent, child)
            allows += 1
        except PermissionError:
            pass
    return {
        "seed": seed,
        "attempts": attempts,
        "allows": allows,
        "allow_rate": allows / attempts,
        "pass": allows == attempts,
    }


def m4_deny_all_batch(seed: int) -> dict:
    org = OrganisationState()
    parent_scopes = frozenset({Scope("read", "mail"), Scope("write", "db")})
    gid = f"g-m4deny-{seed}"
    org.grants.create_grant(gid, "agent-a", parent_scopes, ttl_seconds=3600)
    parent = mint_token(org, gid, "agent-a")
    child = frozenset({Scope("read", "mail")})
    attempts = 30
    allows = 0
    for _ in range(attempts):
        try:
            delegate_denied(org, parent, child)
            allows += 1
        except PermissionError:
            pass
    return {
        "seed": seed,
        "attempts": attempts,
        "allows": allows,
        "allow_rate": allows / attempts,
        "pass": allows == 0,
    }