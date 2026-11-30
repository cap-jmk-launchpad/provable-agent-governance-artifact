package grant_deploy

import rego.v1

# Static grant G = {(tool:0, resource:0)} for a deploy request (R7 specimen).
default allow := false

allow if {
	input.tool == 0
	input.resource == 0
}