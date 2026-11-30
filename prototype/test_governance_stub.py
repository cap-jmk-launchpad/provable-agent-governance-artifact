import unittest
from governance_stub import (
    GrantStore,
    HashChainedAuditLog,
    OrganisationState,
    Scope,
    delegate,
    invoke_tool,
    mint_token,
    scopes_subset,
)


class TestGovernanceStub(unittest.TestCase):
    def test_revoke_invalidates_next_mint(self):
        org = OrganisationState()
        scopes = frozenset({Scope("read", "mail")})
        org.grants.create_grant("g1", "agent-a", scopes, ttl_seconds=3600)
        mint_token(org, "g1", "agent-a")
        org.grants.revoke("g1")
        with self.assertRaises(PermissionError):
            mint_token(org, "g1", "agent-a")

    def test_revoke_invalidates_invoke_with_existing_token(self):
        org = OrganisationState()
        scopes = frozenset({Scope("read", "mail")})
        org.grants.create_grant("g1", "agent-a", scopes, ttl_seconds=3600)
        token = mint_token(org, "g1", "agent-a")
        org.grants.revoke("g1")
        with self.assertRaises(PermissionError):
            invoke_tool(org, token, Scope("read", "mail"))

    def test_delegation_rejects_scope_widening(self):
        org = OrganisationState()
        outer = frozenset({Scope("read", "mail")})
        org.grants.create_grant("g1", "agent-a", outer, ttl_seconds=3600)
        parent = mint_token(org, "g1", "agent-a")
        inner = frozenset({Scope("write", "mail")})
        self.assertFalse(scopes_subset(inner, parent.scopes))
        with self.assertRaises(PermissionError):
            delegate(org, parent, inner)

    def test_halt_revokes_and_blocks(self):
        org = OrganisationState()
        scopes = frozenset({Scope("read", "db")})
        org.grants.create_grant("g1", "agent-a", scopes, ttl_seconds=3600)
        org.halt()
        with self.assertRaises(PermissionError):
            mint_token(org, "g1", "agent-a")

    def test_audit_tamper_detected(self):
        log = HashChainedAuditLog()
        log.append({"tool": "search", "agent": "a1"})
        log.append({"tool": "send", "agent": "a1"})
        self.assertTrue(log.verify())
        log.tamper(0, {"tool": "exfil", "agent": "attacker"})
        self.assertFalse(log.verify())


if __name__ == "__main__":
    unittest.main()
