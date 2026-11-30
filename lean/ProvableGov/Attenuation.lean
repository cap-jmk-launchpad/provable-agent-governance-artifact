import ProvableGov.Operations

namespace ProvableGov

inductive TokenHistory where
  | root (grantScopes : Scopes)
  | delegate (prev : TokenHistory) (newScopes : Scopes)

def TokenHistory.scopes : TokenHistory → Scopes
  | root s => s
  | delegate _ ns => ns

def TokenHistory.WellFormed (h : TokenHistory) (grantScopes : Scopes) : Prop :=
  match h with
  | root s => scopesSubset s grantScopes
  | delegate prev ns =>
    scopesSubset ns (TokenHistory.scopes prev) ∧ TokenHistory.WellFormed prev grantScopes

def TokenHistory.fromMint (grantScopes : Scopes) : TokenHistory :=
  .root grantScopes

def TokenHistory.fromDelegate (prev : TokenHistory) (childScopes : Scopes) : TokenHistory :=
  .delegate prev childScopes

/--
Paper Lemma 1 (Attenuation): along a well-formed Mint/Delegate chain, scopes ⊆ S_G.
-/
theorem lemma1_attenuation (h : TokenHistory) (grantScopes : Scopes)
    (hw : TokenHistory.WellFormed h grantScopes) :
    scopesSubset (TokenHistory.scopes h) grantScopes := by
  cases h with
  | root s =>
    simpa [TokenHistory.WellFormed, TokenHistory.scopes] using hw
  | delegate prev ns =>
    rcases hw with ⟨hsub, hprev⟩
    simpa [TokenHistory.scopes] using scopesSubset.trans hsub (lemma1_attenuation prev grantScopes hprev)

theorem operations_mint_grant_attenuation (cp : ControlPlane) (gid agent : String) (g : Grant)
    (tok : DelegationToken) (hσ : cp.sigma = OrgSigma.Run) (hfind : cp.findGrant gid = some g)
    (hrev : ¬g.revoked) (hagent : agent = g.subject) (h : mint cp gid agent = .inr tok) :
    scopesSubset tok.scopes g.scopes ∧ TokenHistory.WellFormed (TokenHistory.fromMint tok.scopes) g.scopes := by
  have hs := mint_inr_scopes_eq cp gid agent g tok hσ hfind hrev hagent h
  refine ⟨by simpa [hs] using scopesSubset.refl tok.scopes, ?_⟩
  simpa [TokenHistory.WellFormed, TokenHistory.fromMint, TokenHistory.scopes, hs]
    using scopesSubset.refl g.scopes

theorem delegate_history_wellformed (cp : ControlPlane) (parent : DelegationToken) (child : Scopes)
    (prev : TokenHistory) (grantScopes : Scopes)
    (hprev : TokenHistory.WellFormed prev grantScopes)
    (hparent : TokenHistory.scopes prev = parent.scopes)
    (tok : DelegationToken) (h : delegate cp parent child = .inr tok) :
    TokenHistory.WellFormed (TokenHistory.fromDelegate prev child) grantScopes := by
  rcases delegate_success_attenuates cp parent child tok h with ⟨hsub, htok⟩
  have hscope : scopesSubset child (TokenHistory.scopes prev) := by simpa [hparent] using hsub
  simpa [TokenHistory.WellFormed, TokenHistory.fromDelegate, TokenHistory.scopes, htok]
    using And.intro hscope hprev

/--
Operations-linked attenuation: any successful delegate step in the model attenuates scopes.
-/
theorem operations_delegate_attenuation (cp : ControlPlane) (parent : DelegationToken) (child : Scopes)
    (tok : DelegationToken) (h : delegate cp parent child = .inr tok) :
    scopesSubset tok.scopes parent.scopes := by
  rcases delegate_success_attenuates cp parent child tok h with ⟨hsub, htok⟩
  simpa [htok] using hsub

end ProvableGov