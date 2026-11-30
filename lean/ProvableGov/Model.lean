namespace ProvableGov

structure Scope where
  tool : String
  resource : String
  deriving DecidableEq, Repr, Inhabited

inductive OrgSigma
  | Run
  | Halt
  deriving DecidableEq, Repr

abbrev Scopes := List Scope

def scopesSubset (inner outer : Scopes) : Prop := ∀ s, s ∈ inner → s ∈ outer

namespace scopesSubset

theorem refl (xs : Scopes) : scopesSubset xs xs := fun _ h => h

theorem trans {a b c : Scopes} (hab : scopesSubset a b) (hbc : scopesSubset b c) :
    scopesSubset a c := fun s hs => hbc s (hab s hs)

end scopesSubset

structure Grant where
  id : String
  subject : String
  scopes : Scopes
  revoked : Bool := false
  deriving Repr

structure DelegationToken where
  grantId : String
  actor : String
  scopes : Scopes
  deriving Repr

structure ControlPlane where
  sigma : OrgSigma
  grants : List Grant
  deriving Repr

def Grant.lookup (grants : List Grant) (gid : String) : Option Grant :=
  grants.find? (fun g => g.id == gid)

def ControlPlane.findGrant (cp : ControlPlane) (gid : String) : Option Grant :=
  Grant.lookup cp.grants gid

def Grant.isActive (g : Grant) (sigma : OrgSigma) : Prop :=
  ¬ g.revoked ∧ sigma = OrgSigma.Run

def grantActive (cp : ControlPlane) (gid : String) : Bool :=
  match cp.findGrant gid with
  | none => false
  | some g => !g.revoked && cp.sigma == OrgSigma.Run

def grantActiveProp (cp : ControlPlane) (gid : String) : Prop :=
  grantActive cp gid = true

inductive AuthFailure
  | orgHalted
  | grantInactive
  | scopeViolation
  | mintActorMismatch
  | scopeWidening
  deriving DecidableEq, Repr

end ProvableGov