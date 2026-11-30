import ProvableGov.Revocation

namespace ProvableGov

theorem halt_sets_sigma (cp : ControlPlane) : (halt cp).sigma = OrgSigma.Halt := rfl

/--
Paper / R6 **Halt property**: after `Halt()`, organisation state is `Halt` and
`Mint`, `Delegate`, and `Invoke` fail with `orgHalted`.
-/
theorem halt_property (cp : ControlPlane) (gid agent : String) (tok : DelegationToken)
    (req : Scope) (ns : Scopes) :
    (halt cp).sigma = OrgSigma.Halt ∧
    mint (halt cp) gid agent = .inl .orgHalted ∧
    delegate (halt cp) tok ns = .inl .orgHalted ∧
    invoke (halt cp) tok req = .inl .orgHalted := by
  constructor
  · exact halt_sets_sigma cp
  constructor
  · simp [mint, halt, ControlPlane.setSigma, ControlPlane.revokeAll, OrgSigma.Halt]
  constructor
  · simp [delegate, halt, ControlPlane.setSigma, ControlPlane.revokeAll, OrgSigma.Halt]
  · simp [invoke, halt, ControlPlane.setSigma, ControlPlane.revokeAll, OrgSigma.Halt]

end ProvableGov