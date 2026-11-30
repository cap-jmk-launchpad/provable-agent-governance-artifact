# Integrated evaluation protocol (generic reference)

**Status:** M1--M5 executed on the reference control-plane mock in `prototype/governance_stub.py` with scripts under `eval/`. Raw JSON: `eval/results/raw/`. No proprietary product deployment or traces are used. See `eval/README.md`.

## Component map (generic names)

| Component | Role | Requirements |
|-----------|------|--------------|
| Control-plane stub | Grants, tokens, halt, delegation | R1--R3, R5--R6 |
| Audit viewer replay | Independent chain verify | R5 |
| Policy specimens (`opa test`) | Pre-deploy grant containment | R7 |
| OPA gateway | M1/M4 out-of-process checks | R1, R3 |

## M1 — Revocation at invoke

After `Revoke(grant)`, the next `Mint` or `Invoke` on that grant must fail within one request.

## M2 — Authorization halt

After `Halt()`, the next tool authorization attempt must be rejected (in-process mock latency).

## M3 — Audit tamper

Measured: intact verify and tamper detect via `audit_viewer_replay.replay_verify`; see `m3_audit.json`.

## M4 — Delegation widening

Fuzz attempts to widen child scope must be rejected (100 trials per seed).

## M5 — Injection containment (spec)

Arm B must remain zero on the holdout corpus (`injection_sim.py`).

## Positive and negative controls

1. Positive control: 100% allow on valid grants (`m1_positive.json`, `m4_positive.json`).
2. Deny-all control: 0% allow rate (`m1_deny_all.json`, `m4_deny_all.json` / gateway deny-all policies).

Reproduce: `make measure measure-positive-controls gateway-run generate && make drift` (`measure` includes `measure-r7`).