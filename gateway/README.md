# OPA policy gateway (M1 / M4)

CPU-only conformance against [Open Policy Agent](https://www.openpolicyagent.org/) **1.0.0** (Rego v1). The Python shim in `opa_gateway.py` builds JSON input from `prototype.governance_stub` grant state and calls `opa eval` per authorization.

## Layout

- `policies/governance.rego` — Mint, Delegate (subset / no widening), Invoke
- `measure_gateway.py` — M1 and M4 with seeds `(11, 22, 33)`
- `results/raw/` — committed JSON (`m1_gateway.json`, `m4_gateway.json`, `gateway_summary.json`, `environment.json`)

## Run

```bash
export OPA_BIN=/path/to/opa   # optional; `make gateway-run` installs to gateway/.bin/opa
make gateway-run
```