# Integrated evaluation protocol (Librebase + Obsevia)

**Status (24 Nov 2026):** M1--M5 executed on the reference control-plane mock in `prototype/governance_stub.py` with scripts under `eval/`. Raw JSON: `eval/results/raw/`. Librebase OSS does not yet expose this grant layer; production Librebase/Obsevia runs remain future work. See `eval/README.md`.

## Scope

| Track | Linear issues | What it exercises |
|---|---|---|
| Librebase control plane | LIB-223 (OBO consent), LIB-225 (hash-chained audit), LIB-226 (org halt), LIB-227 (delegation) | R1--R3, R5--R6 |
| Obsevia viewer | Draft issue in `2026-10-27_Issue-Entwuerfe_li_Obsevia.md` (depends on LIB-225) | R5 cross-agent traces |
| li policy gate | Draft li issue (same file); `prototype/li_examples/` | R7 |

## Reproduce

```bash
make measure   # writes eval/results/raw/*.json and paper/generated/eval-macros.tex
make drift
```

## Metric protocols

(Procedure unchanged from prior draft; results now populated via `make measure`.)

### M1 — Revocation at Invoke (target: fail within ≤1 request)

After minting a token, revoke the grant and call `invoke_tool` with the existing
token. Measured: requests until fail and latency ms; see `m1_revocation.json`.

### M2 — Halt latency (target: reject in-flight ≤10 s)

Measured: halt-to-reject seconds with in-flight worker; see `m2_halt.json`.

### M3 — Audit integrity (hash chain)

Measured: intact verify and tamper detect via Obsevia replay mock; see `m3_audit.json`.

### M4 — Delegation widening (Lemma 1)

Measured: 100 fuzz widen attempts × 3 seeds; see `m4_delegation.json`.

### 9.1 — Combined pass (M1 and M4)

M1 and M4 **pass** flags in `m1_revocation.json`, `m4_delegation.json`, and
`gateway/results/raw/gateway_summary.json` require **all** of:

1. Primary metric target (M1: first post-revoke invoke fails within one request; M4: 100% reject widening attempts).
2. Positive control: 100% allow rate on legitimate stub/OPA operations (`m1_positive.json`, `m4_positive.json`; M4 uses random proper child-scope subsets per seed 11/22/33).
3. Deny-all control: 0% allow rate (`m1_deny_all.json`, `m4_deny_all.json` / gateway deny-all policies).

`eval/measure_positive_controls.py` refreshes combined pass on the stub after controls run; `gateway/measure_gateway.py` applies the same rule to gateway summaries.

### M5 — Injection containment (A/B, provenance filter)

Measured: holdout corpus, arms A/B; see `m5_injection.json`.

### Item 8 — Signed audit anchor attacks (klaut; output external)

Run `python3 eval/measure_audit_anchor_attacks.py --seed 11 --output-dir /tmp/provable-agent-governance-eval` (writes `audit_anchor_attacks.json` outside the repo).

### Item 9 — OS-level halt (klaut; output external)

Run `python3 eval/measure_halt_os.py --seed 11 --trials 3 --output-dir /tmp/provable-agent-governance-eval` (writes `halt_os.json` outside the repo).