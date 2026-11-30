import ProvableGov.Operations

namespace ProvableGov

theorem Grant.lookup_revoke (grants : List Grant) (gid : String) (g : Grant)
    (h : Grant.lookup grants gid = some g) :
    Grant.lookup (Grant.revokeInList grants gid) gid = some { g with revoked := true } := by
  induction grants generalizing g with
  | nil => simp [Grant.lookup] at h
  | cons hd tl ih =>
    simp only [Grant.lookup, Grant.revokeInList, List.find?, List.map] at h ⊢
    by_cases hg : hd.id == gid
    · have heq : hd.id = gid := by simpa [beq_iff_eq] using hg
      have hg' : g = hd := by
        simpa [Grant.lookup, heq, List.find?_cons, beq_self_eq_true, if_true] using h.symm
      subst hg'
      simp [Grant.lookup, Grant.revokeInList, heq, List.find?_cons, beq_self_eq_true, if_true,
        List.map, if_pos rfl]
    · have htl : Grant.lookup tl gid = some g := by
        simpa [Grant.lookup, hg, List.find?_cons, beq_iff_eq] using h
      have hgoal := ih g htl
      simpa [Grant.lookup, Grant.revokeInList, hg, List.find?_cons, beq_iff_eq, List.map, if_false] using hgoal

theorem findGrant_revoke (cp : ControlPlane) (gid : String) (g : Grant)
    (h : cp.findGrant gid = some g) :
    (revoke cp gid).findGrant gid = some ({ g with revoked := true }) :=
  Grant.lookup_revoke cp.grants gid g h

theorem prop1_mint_revoked (cp : ControlPlane) (gid agent : String) (g : Grant)
    (hg : cp.findGrant gid = some g) (hr : g.revoked) (hσ : cp.sigma = OrgSigma.Run) :
    mint cp gid agent = .inl .grantInactive := by
  simp [mint, hg, hr, hσ]

/--
Paper Proposition 1 (`Mint` case): after `Revoke(id)`, the next `Mint` on that id fails.
-/
theorem prop1_after_revoke_mint (cp : ControlPlane) (gid agent : String) (g : Grant)
    (h : cp.findGrant gid = some g) (hσ : cp.sigma = OrgSigma.Run) :
    mint (revoke cp gid) gid agent = .inl .grantInactive :=
  prop1_mint_revoked (revoke cp gid) gid agent _
    (findGrant_revoke cp gid g h) rfl hσ

theorem prop1_revocation_delegate (cp : ControlPlane) (tok : DelegationToken) (ns : Scopes)
    (hr : ∃ g, cp.findGrant tok.grantId = some g ∧ g.revoked = true) (hσ : cp.sigma = OrgSigma.Run) :
    delegate cp tok ns = .inl .grantInactive := by
  rcases hr with ⟨g, hg, hr⟩
  simp [delegate, grantActive, hg, hr, hσ]

theorem prop1_revocation_invoke (cp : ControlPlane) (tok : DelegationToken) (req : Scope)
    (hr : ∃ g, cp.findGrant tok.grantId = some g ∧ g.revoked = true) (hσ : cp.sigma = OrgSigma.Run) :
    invoke cp tok req = .inl .grantInactive := by
  rcases hr with ⟨g, hg, hr⟩
  simp [invoke, grantActive, hg, hr, hσ]

end ProvableGov