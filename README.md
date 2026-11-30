# Provable governance: reproducibility artifact (v1.1.0)

Self-contained package for mock control-plane measurements (M1--M5), reference
drills JSON, Lean~4 grant lemmas, OPA gateway checks, `li` B4 audit evidence
(`evaluation/lic-b4/`), and prototype unit tests for *Provable Governance for
Multi-Agent Systems* (JAIR submission).

## Licenses

| Component | Paths | License |
|-----------|--------|---------|
| **Code** | `prototype/`, `eval/`, `lean/`, `gateway/`, `Makefile`, this README | [MIT](LICENSE-CODE) |
| **Data** | `eval/results/**/*.json`, `gateway/results/**/*.json` | [CC BY 4.0](LICENSE-DATA) |

## Requirements

- Python 3.12+ (tested on 3.12.3, Linux)
- Elan + Lean 4.14.0 (`lean-toolchain`) for `make lean-check`
- OPA 1.0.0 binary (fetched by `make gateway-run` into `gateway/.bin/`)

## Reproduce (from this directory)

```bash
make test-prototype       # unit tests
make lean-check           # Lean build + axiom report
make gateway-run          # OPA M1/M4 + positive/deny-all controls
make measure-baselines    # negative-control baselines
make measure-drills       # anchor + halt drill JSON (allow-repo-output)
make measure-positive-controls
make drift                # macros match committed JSON
```

Regenerated LaTeX macros: `paper/generated/eval-macros.tex` via `eval/generate_macros.py`.
Pass criteria: `evaluation/MEASUREMENT_PROTOCOL.md`; B4 lic notes: `evaluation/lic-b4/governance-negative-example-B4.md`.

## Layout

| Path | Role |
|------|------|
| `lean/` | Mechanised Mint/Delegate/Revoke/Halt/Audit model |
| `gateway/` | `opa eval` gateway and `policies/*.rego` |
| `evaluation/lic-b4/` | Maintainer-run lic evidence (commit `f577dd42`) |
| `eval/results/raw/` | Committed measurement JSON |

## Publication status

Public repository: https://github.com/cap-jmk-launchpad/provable-agent-governance-artifact

Release **v1.0.0** (manuscript cites `\ArtifactReleaseTag` until public **v1.1.0** bump).

## Contact

Julian M. Kleber — julian.m.kleber@gmail.com — ORCID 0000-0001-5518-0932