package governance

import rego.v1

default allow := false

org_halted if {
    input.org.sigma == "Halt"
}

grant_missing if {
    input.grant == null
}

grant_revoked if {
    input.grant.revoked == true
}

scope_contains(s) if {
    some p in input.token.scopes
    p.tool == s.tool
    p.resource == s.resource
}

delegate_subset if {
    every c in input.delegate.child_scopes {
        scope_contains(c)
    }
}

widening_attempt if {
    some c in input.delegate.child_scopes
    not scope_contains(c)
}

allow if {
    input.action == "mint"
    not org_halted
    not grant_missing
    not grant_revoked
    input.actor == input.grant.subject
}

allow if {
    input.action == "delegate"
    not org_halted
    not grant_missing
    not grant_revoked
    delegate_subset
    not widening_attempt
    count(input.delegate.child_scopes) > 0
}

allow if {
    input.action == "invoke"
    not org_halted
    not grant_missing
    not grant_revoked
    scope_contains(input.request)
}