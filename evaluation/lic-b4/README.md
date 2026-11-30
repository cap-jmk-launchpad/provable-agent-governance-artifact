# lic B4 evidence (grant inline specimens)

Independent audit by the **li** maintainers (2026-11-30) of the governance paper's R7 policy specimens.

## Toolchain pin

- **lic** commit: `f577dd4200301122ad177c7521664c6286c63280` (reports `lic 0.3.0`)
- Clone: `https://github.com/li-langverse/lic` at that SHA
- Run all `lic` commands from the **lic checkout root** (Lean verify stubs live under `scripts/`).

## Evidence command (only accepted proof mode)

Full Lean verification — default `lic build`, no relaxing flags:

```bash
cd /path/to/lic   # checkout at f577dd42…
lic build /path/to/provable-agent-governance/prototype/li_examples/grant_inline_ok.li -o /tmp/grant_inline_ok
lic build /path/to/provable-agent-governance/prototype/li_examples/grant_inline_fail.li -o /tmp/grant_inline_fail
```

Do **not** treat as evidence:

- `lic check` (type check only)
- `lic verify` without `--strict-lean`
- `lic build --allow-open-vc` or `--no-lean-verify` (prints an UNVERIFIED BUILD banner)

## Expected results (maintainer log)

| File | Exit | Notes |
|------|------|--------|
| `grant_inline_ok.li` | 0 | `check-autovc-axioms: ok (nosorry, …)` |
| `grant_inline_fail.li` | 1 | One open call-site goal `((1 = 0) ∧ (0 = 0))` |

See `corrected_matrix.txt` and `governance-negative-example-B4.md` in this directory.

## Superseded specimens

The older `agent_grant_policy_{ok,fail}.li` pair (predicate `grant_contains` in `requires`) is archived under `legacy/` for citation in the audit report. Both files fail full verification on lic `f577dd42`; relaxed modes accept both and do not separate in-grant from out-of-grant calls.

R7 on this repository's CI uses `prototype/li_examples/grant_policy_reference.py` (Python reference semantics matching the inline grant).