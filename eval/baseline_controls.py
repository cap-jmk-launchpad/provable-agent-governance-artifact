"""Negative-control helpers: stub behaviour without governance checks."""

from __future__ import annotations

from governance_stub import DelegationToken, OrganisationState, Scope  # type: ignore


def invoke_tool_cached_bearer(
    org: OrganisationState, token: DelegationToken, req: Scope
) -> None:
    """Skip grant active check (confused-deputy baseline)."""
    if org.halted:
        raise PermissionError("organisation halted")
    if req not in token.scopes:
        raise PermissionError("scope violation")


def delegate_allow_widen(
    org: OrganisationState, parent: DelegationToken, child_scopes: frozenset[Scope]
) -> DelegationToken:
    """Skip subset enforcement (widening baseline)."""
    if org.halted:
        raise PermissionError("organisation halted")
    if not org.grants.is_active(parent.grant_id):
        raise PermissionError("grant inactive")
    return DelegationToken(
        parent.grant_id, parent.delegate, parent.delegate + "->sub", child_scopes
    )