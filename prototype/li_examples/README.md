# li grant-policy specimen (R7)

Small **li** sources that mirror the paper's grant-vs-policy property using the same contract-verification style as the real **lic** corpus (`li-tests/contracts_verify/`). No changes to upstream **li** (freeze); this directory is documentation and a Python reference checker only.

## Provenance (real repo code)

| This file | Pattern copied from (lic @ GitHub mirror) |
|---|---|
| `agent_grant_policy_ok.li` | `caller_requires_ok.li`, `refinement_guard_ok.li` — callee `requires` encodes grant membership; caller must discharge it |
| `agent_grant_policy_fail.li` | `caller_requires_fail.li`, `refinement_call_fail.li` — out-of-grant call must **not** verify |

Upstream paths (develop on GitLab `li-langverse/lic`; mirror: `https://github.com/li-langverse/lic`):

- `li-tests/contracts_verify/caller_requires_ok.li`
- `li-tests/contracts_verify/caller_requires_fail.li`

## Property (maps to Section 4–7 of the paper)

Grant \(G\) allows only `(tool=0, resource=0)` — read mail in the toy encoding. Functions `policy_allow` and `deploy_agent` carry `requires grant_contains(tool, resource)`. The **li** verifier must prove that any call site that type-checks and discharges those obligations only allows requests inside \(G\).

## Verify with lic (when toolchain is installed)

From a **lic** checkout (not required for this repo's CI):

```bash
cd /path/to/lic
lic build li-tests/contracts_verify/caller_requires_ok.li   # smoke: toolchain works
lic build /path/to/provable-agent-governance/prototype/li_examples/agent_grant_policy_ok.li
# Expect: closed verification (same gate family as contracts_verify verify_ok entries)
lic build /path/to/provable-agent-governance/prototype/li_examples/agent_grant_policy_fail.li
# Expect: verification failure (out-of-grant deploy)
```

## Reference semantics (this repo, no lic binary)

```bash
cd prototype && python3 -m unittest li_examples.test_grant_policy_reference -v
```

`grant_policy_reference.py` implements the same allow/deny rules as the `.li` files for reproducibility without the **lic** build.
