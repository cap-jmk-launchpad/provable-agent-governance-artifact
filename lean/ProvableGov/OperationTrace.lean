import ProvableGov.Attenuation
import ProvableGov.Operations

namespace ProvableGov

/--
Trace of successful mint/delegate operations (abstract operation sequence).
-/
inductive OperationTrace where
  | afterMint (grantScopes : Scopes)
  | afterDelegate (prev : OperationTrace) (childScopes : Scopes)

def OperationTrace.scopes : OperationTrace → Scopes
  | afterMint gs => gs
  | afterDelegate _ cs => cs

def OperationTrace.WellFormed (t : OperationTrace) (grantScopes : Scopes) : Prop :=
  match t with
  | afterMint gs => scopesSubset gs grantScopes
  | afterDelegate prev cs =>
    scopesSubset cs (OperationTrace.scopes prev) ∧ OperationTrace.WellFormed prev grantScopes

theorem operation_trace_attenuation (t : OperationTrace) (grantScopes : Scopes)
    (hw : OperationTrace.WellFormed t grantScopes) :
    scopesSubset (OperationTrace.scopes t) grantScopes := by
  cases t with
  | afterMint gs =>
    simpa [OperationTrace.WellFormed, OperationTrace.scopes] using hw
  | afterDelegate prev cs =>
    rcases hw with ⟨hsub, hprev⟩
    simpa [OperationTrace.scopes] using scopesSubset.trans hsub (operation_trace_attenuation prev grantScopes hprev)

theorem operation_trace_mint_step (cp : ControlPlane) (gid agent : String) (g : Grant)
    (tok : DelegationToken) (hσ : cp.sigma = OrgSigma.Run) (hfind : cp.findGrant gid = some g)
    (hrev : ¬g.revoked) (hagent : agent = g.subject) (h : mint cp gid agent = .inr tok) :
    OperationTrace.WellFormed (OperationTrace.afterMint tok.scopes) g.scopes := by
  have hs := mint_inr_scopes_eq cp gid agent g tok hσ hfind hrev hagent h
  simpa [OperationTrace.WellFormed, OperationTrace.scopes, hs] using scopesSubset.refl g.scopes

theorem operation_trace_delegate_step (cp : ControlPlane) (parent : DelegationToken) (child : Scopes)
    (prev : OperationTrace) (grantScopes : Scopes)
    (hprev : OperationTrace.WellFormed prev grantScopes)
    (hparent : OperationTrace.scopes prev = parent.scopes)
    (tok : DelegationToken) (h : delegate cp parent child = .inr tok) :
    OperationTrace.WellFormed (OperationTrace.afterDelegate prev child) grantScopes := by
  rcases delegate_success_attenuates cp parent child tok h with ⟨hsub, htok⟩
  have hscope : scopesSubset child (OperationTrace.scopes prev) := by simpa [hparent] using hsub
  simpa [OperationTrace.WellFormed, OperationTrace.afterDelegate, OperationTrace.scopes, htok]
    using And.intro hscope hprev

theorem operation_trace_attenuation_from_mint_delegate
    (t : OperationTrace) (grantScopes : Scopes) (hw : OperationTrace.WellFormed t grantScopes) :
    scopesSubset (OperationTrace.scopes t) grantScopes :=
  operation_trace_attenuation t grantScopes hw

end ProvableGov