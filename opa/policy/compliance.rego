# Zero Trust device compliance (BF-10, feeds BF-13). Owner: Member 2.
#
# Query:   POST /v1/data/zerotrust/compliance/decision   {"input": {...}}
# Input (built by the sync script from osquery posture collected by Wazuh):
#   {
#     "agent": "PC3-YOUSSEF",                       Wazuh agent.name
#     "posture": {                                  null if no data at all
#       "firewall": "Good",                         normalised by the osquery queries: Good|Poor|Snoozed|Error
#       "autoupdate": "Good",
#       "unencrypted_drives": 0                     count of drives without encryption
#     },
#     "posture_age_s": 42                           seconds since that posture was reported
#   }
# Output:  {"compliant": bool, "reasons": [...], "warnings": [...], "exemptions_applied": [...]}
#
# Fail-closed: no data, stale data or an unknown value means NOT compliant.
package zerotrust.compliance

import rego.v1

default max_posture_age_s := 900

max_posture_age_s := data.zerotrust.max_posture_age_s

exemptions := object.get(data.zerotrust.exemptions, input.agent, {})

posture := input.posture

# null is truthy in Rego: test the type explicitly
has_posture if is_object(input.posture)

# ---------------------------------------------------------------- blocking checks

reasons contains "no posture data for this device" if {
	not has_posture
}

reasons contains msg if {
	has_posture
	not is_number(input.posture_age_s)
	msg := "posture age unknown"
}

reasons contains msg if {
	has_posture
	input.posture_age_s > max_posture_age_s
	msg := sprintf("posture is stale (%d s old, max %d s)", [input.posture_age_s, max_posture_age_s])
}

reasons contains msg if {
	has_posture
	posture.firewall != "Good"
	msg := sprintf("firewall is %v", [posture.firewall])
}

reasons contains "firewall state missing" if {
	has_posture
	not posture.firewall
}

reasons contains msg if {
	has_posture
	not exemptions.disk_encryption
	not posture.unencrypted_drives == 0
	msg := sprintf("disk encryption missing (%v unencrypted drive(s))", [object.get(posture, "unencrypted_drives", "unknown")])
}

# ---------------------------------------------------------------- non-blocking

warnings contains msg if {
	has_posture
	posture.autoupdate != "Good"
	msg := sprintf("automatic updates are %v", [posture.autoupdate])
}

exemptions_applied contains sprintf("%v: %v", [check, why]) if {
	some check, why in exemptions
}

# ---------------------------------------------------------------- decision

decision := {
	"compliant": count(reasons) == 0,
	"reasons": sort([r | some r in reasons]),
	"warnings": sort([w | some w in warnings]),
	"exemptions_applied": sort([e | some e in exemptions_applied]),
}
