# Provable governance: reproducibility artifact

Self-contained package for mock control-plane measurements (M1--M5), reference
drills JSON, prototype unit tests, and `li` policy specimens associated
with *Provable Governance for Multi-Agent Systems* (JAIR submission).

## Licenses

| Component | Paths | License |
|-----------|--------|---------|
| **Code** | `prototype/`, `eval/*.py`, `Makefile`, this README | [MIT](LICENSE-CODE) |
| **Data** | `eval/results/**/*.json` | [CC BY 4.0](LICENSE-DATA) |

## Requirements

- Python 3.12+ (tested on 3.12.3, Linux)

## Reproduce (from this directory)

```bash
make test-prototype    # 15 unit tests
make drift             # macros match committed JSON (canonical run)
# Optional refresh (overwrites JSON under eval/results/raw/):
# make measure && make drift
```

Regenerated LaTeX macros are written to `paper/generated/eval-macros.tex` via
`eval/generate_macros.py`. Pass criteria are in `evaluation/MEASUREMENT_PROTOCOL.md`.

## Publication status

This tree is approved for public release by the author (2026-11-30). The
monorepo `cap-jmk-launchpad/provable-agent-governance` remains private until the
author publishes this directory (e.g. Zenodo or a public repository). No public URL
is assigned in this snapshot.

## Contact

Julian M. Kleber — julian.m.kleber@gmail.com — ORCID 0000-0001-5518-0932