# Lock down OPA's own REST API (opa run --authorization=basic).
# Without this, anyone who can reach port 8181 could PUT a new policy ("everyone is compliant").
# Allowed: asking for a compliance decision, and the health check. Everything else: 401.
package system.authz

import rego.v1

default allow := false

allow if {
	input.method == "POST"
	input.path == ["v1", "data", "zerotrust", "compliance", "decision"]
}

allow if {
	input.method == "GET"
	input.path == ["health"]
}
