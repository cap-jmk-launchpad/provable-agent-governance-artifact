import ProvableGov.Model

namespace ProvableGov

structure AuditEntry where
  seq : Nat
  payload : Nat
  prevHash : Nat
  entryHash : Nat
  deriving Repr, DecidableEq

def genesisHash : Nat := 0

def computeHash (seq payload prevHash : Nat) : Nat :=
  payload + seq + prevHash

def AuditEntry.computedHash (e : AuditEntry) : Nat :=
  computeHash e.seq e.payload e.prevHash

def verifyEntry (prev : Nat) (e : AuditEntry) : Bool :=
  (e.prevHash == prev) && (e.entryHash == e.computedHash)

def verifyChainFrom (prev : Nat) (entries : List AuditEntry) : Bool :=
  match entries with
  | [] => true
  | e :: rest =>
    verifyEntry prev e && verifyChainFrom e.entryHash rest

def verifyChain (entries : List AuditEntry) : Bool :=
  verifyChainFrom genesisHash entries

theorem verifyChain_nil : verifyChain [] = true := rfl

theorem verifyChainFrom_nil (prev : Nat) : verifyChainFrom prev [] = true := rfl

theorem verifyChain_single_valid (e : AuditEntry)
    (hp : e.prevHash = genesisHash) (hhash : e.entryHash = e.computedHash) :
    verifyChain [e] = true := by
  unfold verifyChain verifyChainFrom verifyEntry
  simp [genesisHash, hp, beq_iff_eq, hhash, and_self, verifyChainFrom_nil]

theorem prop2_invalid_hash (prev : Nat) (e : AuditEntry) (h : e.entryHash ≠ e.computedHash) :
    verifyEntry prev e = false := by
  unfold verifyEntry
  simp [beq_iff_eq, and_false, h]

theorem prop2_invalid_prev (prev : Nat) (e : AuditEntry) (h : e.prevHash ≠ prev) :
    verifyEntry prev e = false := by
  unfold verifyEntry
  simp [beq_iff_eq, h]

theorem verifyChainFrom_fail_head (prev : Nat) (e : AuditEntry) (rest : List AuditEntry)
    (h : verifyEntry prev e = false) :
    verifyChainFrom prev (e :: rest) = false := by
  unfold verifyChainFrom
  simp [h]

theorem verifyChainFrom_cons_split (prev : Nat) (e : AuditEntry) (rest : List AuditEntry)
    (h : verifyChainFrom prev (e :: rest) = true) :
    verifyEntry prev e = true ∧ verifyChainFrom e.entryHash rest = true := by
  unfold verifyChainFrom at h
  by_cases he : verifyEntry prev e
  · refine And.intro he ?_
    simp [he, Bool.true_and] at h
    exact h
  · simp [he, Bool.false_and] at h

theorem verifyChainFrom_append_pfx (prev : Nat) (pfx : List AuditEntry) (suffix : List AuditEntry)
    (h : verifyChainFrom prev (pfx ++ suffix) = true) :
    verifyChainFrom prev pfx = true := by
  induction pfx generalizing prev with
  | nil => rfl
  | cons e es ih =>
    rcases verifyChainFrom_cons_split prev e (es ++ suffix) h with ⟨he, htail⟩
    unfold verifyChainFrom
    simpa [he, decide_eq_true_iff] using And.intro he (ih e.entryHash htail)

theorem prop2_audit_payload_tamper (e : AuditEntry) (payload' : Nat)
    (hvalid : e.entryHash = e.computedHash) (hneq : payload' ≠ e.payload) :
    verifyChain [{ e with payload := payload' }] = false := by
  have hnc : ({ e with payload := payload' }).entryHash ≠ ({ e with payload := payload' }).computedHash := by
    intro heq
    apply hneq
    simpa [AuditEntry.computedHash, computeHash, hvalid] using heq.symm
  have ht := prop2_invalid_hash genesisHash { e with payload := payload' } hnc
  unfold verifyChain verifyChainFrom
  simp [ht]

theorem prop2_audit_entryHash_mismatch (e : AuditEntry) (wrong : Nat)
    (hwrong : wrong ≠ e.computedHash) :
    verifyChain [{ e with entryHash := wrong }] = false := by
  have ht := prop2_invalid_hash genesisHash { e with entryHash := wrong } (by simpa using hwrong)
  unfold verifyChain verifyChainFrom
  simp [ht]

theorem prop2_audit_prev_hash_tamper (e : AuditEntry) (badPrev : Nat)
    (hne : badPrev ≠ genesisHash) (hvalid : e.entryHash = e.computedHash) :
    verifyChain [{ e with prevHash := badPrev }] = false := by
  have ht := prop2_invalid_prev genesisHash { e with prevHash := badPrev } hne
  unfold verifyChain verifyChainFrom
  simp [ht]

theorem prop2_audit_two_link_break (e1 e2 : AuditEntry) (h1 : e1.prevHash = genesisHash)
    (hvalid1 : e1.entryHash = e1.computedHash) (brokenPrev : Nat) (hne : brokenPrev ≠ e1.entryHash) :
    verifyChain [e1, { e2 with prevHash := brokenPrev }] = false := by
  have h0 : verifyEntry genesisHash e1 = true := by
    unfold verifyEntry
    simp [h1, genesisHash, beq_iff_eq, hvalid1, and_true]
  have ht := verifyChainFrom_fail_head e1.entryHash { e2 with prevHash := brokenPrev } [] <|
    prop2_invalid_prev e1.entryHash { e2 with prevHash := brokenPrev } hne
  unfold verifyChain verifyChainFrom
  simp [h0, ht]

/--
Payload tamper at any index along a previously valid suffix (abstract-hash model).
-/
private theorem verifyEntry_prev_of_true (prev : Nat) (e : AuditEntry) (h : verifyEntry prev e = true) :
    e.prevHash = prev := by
  unfold verifyEntry at h
  simp [beq_iff_eq] at h
  exact h.1

theorem prop2_audit_payload_tamper_at_index (prev : Nat) (pfx : List AuditEntry)
    (e : AuditEntry) (suffix : List AuditEntry) (payload' : Nat)
    (hchain : verifyChainFrom prev (pfx ++ e :: suffix) = true)
    (hne : payload' ≠ e.payload) (hhash : e.entryHash = e.computedHash) :
    verifyChainFrom prev (pfx ++ [{ e with payload := payload' }] ++ suffix) = false := by
  induction pfx generalizing prev hne hhash with
  | nil =>
    rcases verifyChainFrom_cons_split prev e suffix hchain with ⟨he, _⟩
    have hnc : ({ e with payload := payload' }).entryHash ≠ ({ e with payload := payload' }).computedHash := by
      intro heq
      apply hne
      simpa [AuditEntry.computedHash, computeHash, hhash] using heq.symm
    exact verifyChainFrom_fail_head prev { e with payload := payload' } suffix <|
      prop2_invalid_hash prev { e with payload := payload' } hnc
  | cons e0 ps ih =>
    rcases verifyChainFrom_cons_split prev e0 (ps ++ e :: suffix) hchain with ⟨he0, hrest⟩
    have hf := ih e0.entryHash hrest hne hhash
    dsimp [verifyChainFrom]
    rw [he0, Bool.true_and]
    exact hf
  termination_by pfx.length

theorem prop2_audit_entryHash_tamper_at_index (prev : Nat) (pfx : List AuditEntry)
    (e : AuditEntry) (suffix : List AuditEntry) (wrong : Nat)
    (hchain : verifyChainFrom prev (pfx ++ e :: suffix) = true)
    (hwrong : wrong ≠ e.computedHash) :
    verifyChainFrom prev (pfx ++ [{ e with entryHash := wrong }] ++ suffix) = false := by
  induction pfx generalizing prev hwrong with
  | nil =>
    rcases verifyChainFrom_cons_split prev e suffix hchain with ⟨_, _⟩
    have hnc : ({ e with entryHash := wrong }).entryHash ≠ ({ e with entryHash := wrong }).computedHash :=
      by simpa using hwrong
    exact verifyChainFrom_fail_head prev { e with entryHash := wrong } suffix <|
      prop2_invalid_hash prev { e with entryHash := wrong } hnc
  | cons e0 ps ih =>
    rcases verifyChainFrom_cons_split prev e0 (ps ++ e :: suffix) hchain with ⟨he0, hrest⟩
    have hf := ih e0.entryHash hrest hwrong
    dsimp [verifyChainFrom]
    rw [he0, Bool.true_and]
    exact hf
  termination_by pfx.length

theorem prop2_audit_prevHash_tamper_at_index (prev : Nat) (pfx : List AuditEntry)
    (e : AuditEntry) (suffix : List AuditEntry) (badPrev : Nat)
    (hchain : verifyChainFrom prev (pfx ++ e :: suffix) = true)
    (hne : badPrev ≠ e.prevHash) (hhash : e.entryHash = e.computedHash) :
    verifyChainFrom prev (pfx ++ [{ e with prevHash := badPrev }] ++ suffix) = false := by
  induction pfx generalizing prev hne hhash with
  | nil =>
    rcases verifyChainFrom_cons_split prev e suffix hchain with ⟨he, _⟩
    have hp := verifyEntry_prev_of_true prev e he
    exact verifyChainFrom_fail_head prev { e with prevHash := badPrev } suffix <|
      prop2_invalid_prev prev { e with prevHash := badPrev } (hp ▸ hne)
  | cons e0 ps ih =>
    rcases verifyChainFrom_cons_split prev e0 (ps ++ e :: suffix) hchain with ⟨he0, hrest⟩
    have hf := ih e0.entryHash hrest hne hhash
    dsimp [verifyChainFrom]
    rw [he0, Bool.true_and]
    exact hf
  termination_by pfx.length

end ProvableGov