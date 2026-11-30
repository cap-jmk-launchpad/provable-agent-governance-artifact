# R7 policy specimens (generic reference)

Static grant containment \(G=\{(0,0)\}\) for deploy requests.

| File | Role |
|------|------|
| `grant_deploy.rego` | Pre-deploy allow rule on `(tool, resource)` |
| `grant_deploy_test.rego` | `opa test` in-grant / out-of-grant cases |
| `grant_policy_reference.py` | Python reference semantics (CI unit tests) |

Reproduce:

```bash
make measure-r7          # writes eval/results/raw/r7_policy_check.json
cd prototype && python3 -m unittest policy_examples.test_grant_policy_reference -v
```