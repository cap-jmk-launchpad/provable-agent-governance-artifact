# li grant-policy specimens (R7)

Contract-annotated **li** sources for the paper's static grant-containment example.
CI in this repository uses the Python reference checker only; full verification requires **lic** (see `evaluation/lic-b4/`).

## Current specimens

| File | Role |
|------|------|
| `grant_inline_ok.li` | In-grant call `deploy_agent(0,0)`; grant \(G=\{(0,0)\}\) inlined in `requires` |
| `grant_inline_fail.li` | Out-of-grant call `deploy_agent(1,0)`; sole violation is callee `requires` |

Superseded predicate-style files are archived under `evaluation/lic-b4/legacy/`.

## Verify with lic (evidence mode only)

Pin **lic** to commit `f577dd4200301122ad177c7521664c6286c63280` and run from the **lic checkout root**:

```bash
cd /path/to/lic   # at f577dd42…
lic build /path/to/provable-agent-governance/prototype/li_examples/grant_inline_ok.li -o /tmp/grant_inline_ok
lic build /path/to/provable-agent-governance/prototype/li_examples/grant_inline_fail.li -o /tmp/grant_inline_fail
```

Use default flags only (no `--allow-open-vc`, no `--no-lean-verify`).
`lic check` and `lic verify` without `--strict-lean` are **not** evidence of verification.

Expected results on lic `f577dd42` (maintainer log in `evaluation/lic-b4/corrected_matrix.txt`):

- `grant_inline_ok.li`: exit 0, `check-autovc-axioms: ok (nosorry, …)`
- `grant_inline_fail.li`: exit 1, one open false call-site goal

Full audit write-up: `evaluation/lic-b4/governance-negative-example-B4.md`.

## Reference semantics (this repo, no lic binary)

```bash
cd prototype && python3 -m unittest li_examples.test_grant_policy_reference -v
```

`grant_policy_reference.py` encodes the same grant \(G\) as the inline specimens.