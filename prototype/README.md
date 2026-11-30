# Governance evaluation stub (toy)

Self-contained, in-memory primitives matching the paper's evaluation sketch. No Librebase credentials or network calls.

## What it models

- Consent grants with revocation checked on the next token mint (`GrantStore`, `OrganisationState`)
- Attenuating delegation: child scopes must be a subset of parent scopes
- Organisation halt: revokes all grants and blocks mint/delegate
- Hash-chained audit log with offline verification

## Run tests

```bash
cd prototype
python3 -m unittest -v
```

## Planned integration (not implemented here)

Full-stack measurements against Librebase, Obsevia, and li are tracked as Linear issues LIB-223 through LIB-227. See `evaluation/MEASUREMENT_PROTOCOL.md` for the integrated test protocol (placeholders only until runs complete).

### li policy specimen (R7)

`li_examples/` holds `.li` sources in the same contract style as **lic** `li-tests/contracts_verify/` (see `li_examples/README.md`). Python reference tests:

```bash
cd prototype && python3 -m unittest li_examples.test_grant_policy_reference -v
```

This stub exists only to make the evaluation criteria in the paper reproducible at the logic layer.
