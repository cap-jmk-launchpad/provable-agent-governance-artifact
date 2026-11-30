import ProvableGov.Model

namespace ProvableGov

def scopesSubsetBool (inner outer : Scopes) : Bool :=
  inner.all fun s => outer.contains s

theorem scopesSubsetBool_true_iff (inner outer : Scopes) :
    scopesSubsetBool inner outer = true ↔ scopesSubset inner outer := by
  unfold scopesSubsetBool scopesSubset
  rw [List.all_eq_true]
  constructor
  · intro h s hs
    simpa using h s hs
  · intro h s hs
    simpa using h s hs

def ControlPlane.setSigma (cp : ControlPlane) (σ : OrgSigma) : ControlPlane :=
  { cp with sigma := σ }

def Grant.revokeInList (grants : List Grant) (gid : String) : List Grant :=
  grants.map fun g => if g.id == gid then { g with revoked := true } else g

def ControlPlane.revokeGrant (cp : ControlPlane) (gid : String) : ControlPlane :=
  { cp with grants := Grant.revokeInList cp.grants gid }

def ControlPlane.revokeAll (cp : ControlPlane) : ControlPlane :=
  { cp with grants := cp.grants.map fun g => { g with revoked := true } }

def mint (cp : ControlPlane) (gid : String) (agent : String) : Sum AuthFailure DelegationToken :=
  if cp.sigma = OrgSigma.Halt then
    .inl .orgHalted
  else
    match cp.findGrant gid with
    | none => .inl .grantInactive
    | some g =>
      if g.revoked then .inl .grantInactive
      else if agent ≠ g.subject then .inl .mintActorMismatch
      else .inr ⟨gid, agent, g.scopes⟩

theorem mint_inr_scopes_eq (cp : ControlPlane) (gid agent : String) (g : Grant) (tok : DelegationToken)
    (hσ : cp.sigma = OrgSigma.Run) (hfind : cp.findGrant gid = some g) (hrev : ¬g.revoked)
    (hagent : agent = g.subject) (h : mint cp gid agent = .inr tok) : tok.scopes = g.scopes := by
  unfold mint at h
  simp [hσ, hfind, hrev, beq_iff_eq, hagent] at h
  cases h
  rfl

def delegate (cp : ControlPlane) (parent : DelegationToken) (childScopes : Scopes) :
    Sum AuthFailure DelegationToken :=
  if cp.sigma = OrgSigma.Halt then
    .inl .orgHalted
  else if !(grantActive cp parent.grantId) then
    .inl .grantInactive
  else if !(scopesSubsetBool childScopes parent.scopes) then
    .inl .scopeWidening
  else
    .inr { parent with actor := parent.actor ++ "->sub", scopes := childScopes }

theorem delegate_success_attenuates (cp : ControlPlane) (parent : DelegationToken) (child : Scopes)
    (tok : DelegationToken) (h : delegate cp parent child = .inr tok) :
    scopesSubset child parent.scopes ∧ tok.scopes = child := by
  unfold delegate at h
  by_cases hs : cp.sigma = OrgSigma.Halt <;> simp [hs] at h
  by_cases hga : grantActive cp parent.grantId <;> simp [hga] at h
  by_cases hsub : scopesSubsetBool child parent.scopes
  · simp [hsub] at h
    rcases h with rfl
    refine ⟨(scopesSubsetBool_true_iff child parent.scopes).mp hsub, rfl⟩
  · simp [hsub] at h

def invoke (cp : ControlPlane) (tok : DelegationToken) (req : Scope) : Sum AuthFailure Unit :=
  if cp.sigma = OrgSigma.Halt then
    .inl .orgHalted
  else if !(grantActive cp tok.grantId) then
    .inl .grantInactive
  else if req ∉ tok.scopes then
    .inl .scopeViolation
  else
    .inr ()

def revoke (cp : ControlPlane) (gid : String) : ControlPlane :=
  cp.revokeGrant gid

def halt (cp : ControlPlane) : ControlPlane :=
  (cp.setSigma OrgSigma.Halt).revokeAll

end ProvableGov