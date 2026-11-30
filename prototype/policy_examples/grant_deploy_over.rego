package grant_deploy_over

import rego.v1

# Mutant specimen: over-grants (must fail exhaustive containment checks).
default allow := false

allow if {
	input.tool >= 0
	input.resource >= 0
}