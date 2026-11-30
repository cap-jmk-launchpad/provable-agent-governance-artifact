# Mechanised grants (Lean 4)

Toolchain: `lean-toolchain` pins `leanprover/lean4:v4.14.0`. No Mathlib dependency.

## Commands

From repository root:

```bash
make lean-check
```

Runs `lake build`, rejects `sorry`/`admit`, and prints `#print axioms` for theorems below.

## Interpretation vs paper

| Topic | Paper | This mechanisation |
|---|---|---|
| Grant expiry | active when \(t \le \mathit{exp}\) | Omitted; revocable grants only (§2 limitation) |
| Audit hash | SHA-256 chain | Abstract `payload + seq + prevHash` binding (Prop. 2: no re-hash) |
| Prop. 1 | Mint / Delegate / Invoke | Mint + Delegate/Invoke on revoked grant (`prop1_*`) |
| Lemma 1 | Mint/Delegate while \(\sigma=\mathit{Run}\) | `TokenHistory.WellFormed` guards each Delegate step |

## Paper statement → Lean theorem

| Paper | Lean name |
|---|---|
| Lemma 1 (Attenuation) | `ProvableGov.lemma1_attenuation` |
| Proposition 1 (Revocation) | `ProvableGov.prop1_after_revoke_mint`, `prop1_revocation_delegate`, `prop1_revocation_invoke` |
| Halt property (R6) | `ProvableGov.halt_property` |
| Proposition 2 (Audit, no re-hash) | `ProvableGov.prop2_audit_payload_tamper`, `prop2_audit_entryHash_mismatch` |

## Axioms (`lake env lean scripts/print_axioms.lean`)

Committed snapshot: `axioms-print.txt`. Expected extras beyond definitional equality: `propext`, `Quot.sound` on some string/`if` branches only; no custom axioms, no `Classical.choice`.