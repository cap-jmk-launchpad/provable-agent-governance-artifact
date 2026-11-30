# M1–M5 measurement harness (generic reference)

| Metric | Pass rule | Backend | Notes |
|--------|-----------|---------|-------|
| M1 Revocation | ≤1 request | `prototype/governance_stub.py` | In-repo control-plane stub (grant revoke → next mint fails). |
| M2 Halt | Reject after halt | Same stub | Authorization halt, not OS kill. |
| M3 Audit | Tamper detected | Stub log + `eval/audit_viewer_replay.py` | Independent hash-chain replay of exported entries. |
| M4 Delegation | 0% widen | Same stub | Random proper child-scope subsets (seeds 11/22/33). |
| M5 Injection | Arm B = 0 | `eval/injection_sim.py` | Holdout corpus specification check. |

Run: `make measure` from repo root. Environment metadata: `eval/results/environment.json`.