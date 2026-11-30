# B4: lic and the governance paper's negative li-policy example

Date: 2026-11-30 (Europe/Berlin). Read-only investigation. No merges, pushes, deletions, restarts or messages.

## Verdict: (b) the example is wrong, not a lic soundness bug

- lic main at f577dd4200301122ad177c7521664c6286c63280 (reports `lic 0.3.0`) **rejects** `agent_grant_policy_fail.li` with full verification (default `lic build`, Lean on, no `--allow-open-vc`, no `--no-lean-verify`): exit 1, 4 open proof obligations.
- The box's older 0.3.0 build (`<LIC_CHECKOUT> lic @ f70d1357, 2026-11-25) does the same.
- The "accepted" result only shows up with commands that **do not prove anything**:
  - `lic check` (type check only): exit 0.
  - `lic verify` with no `--strict-lean` (prints a VC summary only): exit 0.
  - `lic build --allow-open-vc --no-lean-verify`: exit 0, and it prints the `UNVERIFIED BUILD` banner.
  - `lic build --allow-open-vc` (Lean on, open goals allowed): exit 0.
- The specimen pair also doesn't discriminate. The **positive** `agent_grant_policy_ok.li` is rejected too under full verification (3 open obligations). Under full verification both are rejected; under any relaxed mode both are accepted. It can't show that lic separates in-grant from out-of-grant calls.

## Where the examples are
- `prototype/li_examples (identical to `<LIC_CHECKOUT>
- The README there says to use `lic build <file>`, expecting the fail case to "fail verification". It names no flags and no lic SHA. `paper-db/src/gov_REVIEW_pr1.md` only says "optional, external toolchain".
- There's no `lic` on the box PATH. The 0.3.0 binaries on the box are `<LIC_CHECKOUT> and `<LIC_CHECKOUT> I found no log of how the Researcher ran it. The acceptance is consistent with `check`, plain `verify`, or the dev flags.

## Why the specimen doesn't work (generated AutoVC, identical on 0.3.0 and main)
1. The grant is written as a **predicate-function call in `requires`**: `requires grant_contains(tool, resource)`.
2. `grant_contains`'s ensures `result == ((tool == 0) and (resource == 0))` is closed by the "static witness" (the return expression matches the ensures). Its Lean Prop becomes `True` (`compiler/verify/vc_emit_lean_contract.cpp:700-718`), so callers can't use what the predicate means.
3. That makes `requires grant_contains(a,b)` become `∀ b, True → b`, which is logically False. At call sites lic emits `/-! VC call-site requires (open, unsupported) -/ ... : Prop := False` (`compiler/verify/vc_emit_lean_calls.cpp:41-58`: "open goal (no proof, never True)"). This is **fail-closed**. The call can never be discharged, whether it's in the grant (ok, `deploy_agent(0,0)`) or outside it (fail, `deploy_agent(1,0)`).
4. The fail file also has a second, unrelated violation (`main ensures result == 1` while `deploy_agent ensures result == 0`). So it wasn't a minimal "grant only" negative to begin with.

Result: lic rejects the negative example, but because the predicate encoding isn't supported, not because it refutes the out-of-grant call. It rejects the positive for the same reason.

## Soundness probes (lic main, default build, all rejected as expected)
- `b4/probe_vacuous_hyp.li`: requires via the erased predicate, body returns 1 against `ensures result == 0`, no callers. Rejected (1 open). The False-equivalent hypothesis is **not** used to prove the body vacuously.
- `b4/probe_hyp2..4.li`: same predicate hypothesis with `ensures result >= 5 / result == a+1 / result > a`. All rejected (1 open each).
- Minor latent hazard, not a bug today: the li-hyp for such requires is logically False. If a future discharger consumes the `requires` hypothesis (`intro hpre`) on these, it could prove anything. That's worth a regression test (see below).

## Corrected specimens (actually run on lic main, default full verification)
`evaluation/lic-b4/grant_inline_ok.li`:
```li
def deploy_agent(req_tool: int, req_resource: int) -> int
  requires (req_tool == 0) and (req_resource == 0)
  ensures result == 0
  decreases 0
=
  return 0

def main() -> int
  requires true
  ensures result == 0
  decreases 0
=
  return deploy_agent(0, 0)
```
-> `build ok`, `check-autovc-axioms: ok (nosorry, 16 AutoVC declarations, kernel re-checked)`, exit 0. The call-site VC `((0 = 0) ∧ (0 = 0))` is proved by omega.

`evaluation/lic-b4/grant_inline_fail.li` (the same, with `deploy_agent(1, 0)`; the grant is the only violation):
-> exit 1, `1 proof obligation(s) still need a Lean proof`. The open goal is `vc_main_call0_deploy_agent_requires_0 : Prop := ((1 = 0) ∧ (0 = 0))`, which is false.
Note: for the simpler `caller_requires_fail.li`, lic gives a hard E0304 refutation at type check. For this conjunction it only leaves an open (false) goal. It's still rejected, but the error message is less clear. That's a diagnostics/completeness nice-to-have, not soundness.

If the paper wants to keep a named `grant_contains` predicate, lic can't currently propagate a static-witness ensures into callers. That's a feature gap (the predicate's postcondition is erased to True). Until that's fixed, the specimen must inline the grant condition in `requires`.

## Recommendations (no action taken)
1. Researcher: replace the specimens with grant_inline_{ok,fail}.li (or equivalent). The README must say: run from a lic checkout at a named SHA, `lic build <f> -o <out>` with **no** `--allow-open-vc` / `--no-lean-verify`, and don't use `lic check` / `lic verify` without `--strict-lean` as evidence. Expected results: ok exit 0 with the nosorry axiom audit; fail exit 1 with an open false call-site goal.
2. lic (optional, needs Julian's yes for any MR):
   - Enhancement: keep the real Prop for static-witness ensures, or emit it next to the `True` witness, so predicate calls in `requires` can be discharged.
   - Regression tests: `probe_vacuous_hyp.li` and `grant_inline_fail.li` as must-reject in `li-tests/contracts_verify`.
   - UX: `lic verify` exits 0 with open goals unless `--strict-lean` is passed. This is easy to misread as "verified". Add this to the audit plan next to the UNVERIFIED-build item.

## Commands (excerpt)
```
# main build on the box (a Linux build host only read via git fetch over ssh; no worktree, nothing changed on a Linux build host)
cd <LIC_CHECKOUT> && git init && git fetch --depth 1 <LIC_CHECKOUT> f577dd4200301122ad177c7521664c6286c63280 && git checkout FETCH_HEAD
source scripts/llvm-env.sh; li_detect_llvm_dir; li_detect_compilers; cmake -B build -G Ninja -DLLVM_DIR=$LLVM_DIR; nice cmake --build build -j 6 --target lic
# matrix (run from the lic checkout root; outside it, build fails closed: scripts/lean-verify-stub.sh missing)
L=build/compiler/lic/lic
$L build --build-dir=B -o out agent_grant_policy_fail.li   # exit 1, 4 open
$L build --build-dir=B -o out agent_grant_policy_ok.li     # exit 1, 3 open
$L verify --strict-lean agent_grant_policy_fail.li         # exit 1 (open_vc_goals=4)
$L check  agent_grant_policy_fail.li                       # exit 0 (type check only)
$L verify agent_grant_policy_fail.li                       # exit 0 (summary only)
$L build --allow-open-vc --no-lean-verify -o out agent_grant_policy_fail.li  # exit 0, UNVERIFIED BUILD banner
$L build --allow-open-vc -o out agent_grant_policy_fail.li # exit 0
```
Full outputs: `main_matrix.txt`, `corrected_matrix.txt`. Generated AutoVC: `evaluation/lic-b4/bd*/generated/AutoVC.lean` (bd030_* = old 0.3.0, bdmain_* = main; byte-identical for the fail case).