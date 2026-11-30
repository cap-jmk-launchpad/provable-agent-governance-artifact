import Lake
open Lake DSL

package «ProvableAgentGovernance» where
  version := v!"0.1.0"

@[default_target]
lean_lib «ProvableGov» where
  roots := #[`ProvableGov]