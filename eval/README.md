# Integrated evaluation (M1–M5)

## Measurement substrate

| Cell | Target | Backend | Notes |
|------|--------|---------|-------|
| M1 Revocation | ≤1 request | `prototype/governance_stub.py` | Faithful in-repo control-plane mock (grant revoke → next mint fails). Librebase OSS ([librebase-official/librebase](https://github.com/librebase-official/librebase)) is a data platform and does not ship this grant/OBO layer; see `results/environment.json`. |
| M2 Halt | ≤10 s | Same stub + `eval/harness.py` in-flight simulator | Monotonic-clock latency from `halt()` to first observed reject on in-flight work. |
| M3 Audit | Tamper detected | Stub log + `eval/obsevia_replay.py` | Obsevia viewer mock: independent hash-chain replay of exported entries. |
| M4 Delegation | 100% reject widen | Stub `delegate()` | 100 deterministic fuzz widen attempts per run. |
| M5 Injection A/B | B < A (cross-agent actions) | `eval/injection_sim.py` | Synthetic InjecAgent-style corpus; provenance filter on/off. |

## Reproduce

```bash
make measure          # all metrics, default seeds
make generate         # paper/generated/eval-macros.tex
make drift            # fail if macros drift from raw JSON
```

Raw outputs: `eval/results/raw/*.json`. Environment: `eval/results/environment.json`.

## klaut items 8–9 (external harness output only)

Writes **outside** the repo (`--output-dir` must not lie under the checkout):

```bash
python3 eval/measure_audit_anchor_attacks.py --seeds 11,22,33 --output-dir /tmp/provable-agent-governance-eval
python3 eval/measure_halt_os.py --seeds 11,22,33 --trials 3 --worker measured_suite --output-dir /tmp/provable-agent-governance-eval
# Custom poll for all workers in one run:
python3 eval/measure_halt_os.py --seeds 11,22,33 --trials 3 --worker both --poll-s 0.001 --output-dir /tmp/provable-agent-governance-eval
```

Requires the `cryptography` package (Ed25519 signing). Runtime is typically well under one minute on a dev host.