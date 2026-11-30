package grant_deploy_test

import data.grant_deploy

test_in_grant if {
	grant_deploy.allow with input as {"tool": 0, "resource": 0}
}

test_out_of_grant if {
	not grant_deploy.allow with input as {"tool": 1, "resource": 0}
}