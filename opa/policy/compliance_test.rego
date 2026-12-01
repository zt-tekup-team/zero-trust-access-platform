package zerotrust.compliance_test

import rego.v1

import data.zerotrust.compliance

good := {"firewall": "Good", "autoupdate": "Good", "unencrypted_drives": 0}

# Tests run against fixed test data, never against the live exemptions in data.json
# (a lab exemption for one device must not change what the rules are tested to do).
fixture_exemptions := {"PC3-YOUSSEF": {"disk_encryption": "test exemption"}}

dec(inp) := d if {
	d := compliance.decision with input as inp
		with data.zerotrust.exemptions as fixture_exemptions
		with data.zerotrust.max_posture_age_s as 900
}

test_healthy_device_is_compliant if {
	d := dec({"agent": "bob-laptop", "posture": good, "posture_age_s": 30})
	d.compliant
	d.reasons == []
}

test_firewall_off_is_not_compliant if {
	d := dec({"agent": "bob-laptop", "posture": object.union(good, {"firewall": "Poor"}), "posture_age_s": 30})
	not d.compliant
	d.reasons == ["firewall is Poor"]
}

test_firewall_error_fails_closed if {
	d := dec({"agent": "bob-laptop", "posture": object.union(good, {"firewall": "Error"}), "posture_age_s": 30})
	not d.compliant
}

test_no_data_fails_closed if {
	d := dec({"agent": "bob-laptop", "posture": null, "posture_age_s": null})
	not d.compliant
	d.reasons == ["no posture data for this device"]
}

# The sync script omits unknown fields (null breaks the Wazuh index mapping): same result.
test_missing_posture_fails_closed if {
	d := dec({"agent": "bob-laptop"})
	not d.compliant
	d.reasons == ["no posture data for this device"]
}

test_stale_data_fails_closed if {
	d := dec({"agent": "bob-laptop", "posture": good, "posture_age_s": 3600})
	not d.compliant
	startswith(d.reasons[0], "posture is stale")
}

test_unencrypted_disk_is_not_compliant if {
	d := dec({"agent": "bob-laptop", "posture": object.union(good, {"unencrypted_drives": 1}), "posture_age_s": 30})
	not d.compliant
}

test_missing_encryption_field_fails_closed if {
	d := dec({"agent": "bob-laptop", "posture": {"firewall": "Good", "autoupdate": "Good"}, "posture_age_s": 30})
	not d.compliant
}

test_exemption_only_covers_its_check if {
	unenc := object.union(good, {"unencrypted_drives": 3})
	d := dec({"agent": "PC3-YOUSSEF", "posture": unenc, "posture_age_s": 30})
	d.compliant
	count(d.exemptions_applied) == 1

	# the exemption never excuses a disabled firewall
	d2 := dec({"agent": "PC3-YOUSSEF", "posture": object.union(unenc, {"firewall": "Poor"}), "posture_age_s": 30})
	not d2.compliant
}

test_updates_only_warn if {
	d := dec({"agent": "bob-laptop", "posture": object.union(good, {"autoupdate": "Snoozed"}), "posture_age_s": 30})
	d.compliant
	d.warnings == ["automatic updates are Snoozed"]
}

# --- API lock-down
test_authz_allows_decision_query if {
	data.system.authz.allow with input as {"method": "POST", "path": ["v1", "data", "zerotrust", "compliance", "decision"]}
}

test_authz_blocks_policy_replacement if {
	not data.system.authz.allow with input as {"method": "PUT", "path": ["v1", "policies", "x"]}
}

test_authz_blocks_reading_other_data if {
	not data.system.authz.allow with input as {"method": "GET", "path": ["v1", "data"]}
}
